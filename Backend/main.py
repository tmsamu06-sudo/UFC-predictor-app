import asyncio
import logging
from pathlib import Path
import sys
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright
from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, NonNegativeInt

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from AI import scraper

try:
    from .prediction import win_probabilities
except ImportError:
    from prediction import win_probabilities

app = FastAPI(title="CageIQ")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
)

events_path = Path(scraper.__file__).parent / "data" / "master_upcoming.csv"
refresh_lock = asyncio.Lock()
logger = logging.getLogger(__name__)


@app.get("/events")
def get_events() -> FileResponse:
    if not events_path.is_file():
        raise HTTPException(status_code=404, detail="No saved events.")
    return FileResponse(
        events_path, media_type="text/csv", headers={"Cache-Control": "no-store"}
    )


async def wait_for_disconnect(request: Request):
    while True:
        message = await request.receive()
        if message["type"] == "http.disconnect":
            return


async def fetch_event_data(playwright):
    browser = await playwright.chromium.launch(headless=True)
    try:
        events = await scraper.fetch_upcoming_events(browser)
        fights = await scraper.fetch_upcoming_fights(browser, events)
        fighters = await scraper.fetch_upcoming_fighters(browser, fights)
        return events, fights, fighters
    finally:
        await browser.close()


@app.post("/events/refresh")
async def refresh_events(request: Request) -> FileResponse:
    if refresh_lock.locked():
        raise HTTPException(status_code=409, detail="Events are already refreshing.")

    async with refresh_lock:
        try:
            async with async_playwright() as playwright:
                disconnect = asyncio.create_task(wait_for_disconnect(request))
                fetch = asyncio.create_task(fetch_event_data(playwright))
                try:
                    await asyncio.wait(
                        (fetch, disconnect), return_when=asyncio.FIRST_COMPLETED
                    )
                    if disconnect.done():
                        raise HTTPException(status_code=499, detail="Refresh canceled.")
                    events, fights, fighters = fetch.result()
                finally:
                    disconnect.cancel()
                    fetch.cancel()
                    await asyncio.gather(fetch, disconnect, return_exceptions=True)

            if await request.is_disconnected():
                raise HTTPException(status_code=499, detail="Refresh canceled.")
            scraper.create_master_upcoming_dataset(events, fights, fighters)
        except (PlaywrightError, ValueError, OSError) as exc:
            logger.exception("Events refresh failed")
            raise HTTPException(
                status_code=502,
                detail=f"Could not refresh events: {exc}",
            ) from exc

        return get_events()


Ratio = Annotated[float, Field(ge=0, le=1)]


class FighterStats(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    fighter_id: str | None = None
    wins: NonNegativeInt
    losses: NonNegativeInt
    draws: NonNegativeInt
    age: int | None = Field(default=None, gt=0)
    height: float | None = Field(default=None, gt=0)
    reach: float | None = Field(default=None, gt=0)
    stance: str | None = None
    sig_str_acc: Ratio | None = None
    takedown_def: Ratio | None = None
    fights_sum: NonNegativeInt | None = None
    oct_time_sum: NonNegativeFloat | None = None
    sig_str_per_min: NonNegativeFloat | None = None
    sig_str_abs_per_min: NonNegativeFloat | None = None
    sig_str_def: Ratio | None = None
    takedowns_per_fight: NonNegativeFloat | None = None
    takedown_acc: Ratio | None = None
    sub_atts_per_15_mins: NonNegativeFloat | None = None
    knockdowns_per_15_mins: NonNegativeFloat | None = None


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    red: FighterStats
    blue: FighterStats
    location: str | None = None


class Prediction(BaseModel):
    red_win_probability: float = Field(ge=0, le=100)
    blue_win_probability: float = Field(ge=0, le=100)


@app.post("/predict")
def predict(request: PredictRequest) -> Prediction:
    red, blue = win_probabilities(request.red, request.blue, request.location)
    return Prediction(red_win_probability=red, blue_win_probability=blue)
