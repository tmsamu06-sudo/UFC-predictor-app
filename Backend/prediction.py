import csv
import json
import math
from functools import cache
from pathlib import Path

from AI.XGBoostTree import DecisionTreeBooster

ai_dir = Path(__file__).resolve().parents[1] / "AI"


@cache
def load_model():
    with (ai_dir / "model.json").open(encoding="utf-8") as file:
        return json.load(file)


@cache
def fighter_history():
                                                                            
    path = ai_dir / "data" / "master.csv"
    totals = {}
    if not path.is_file():
        return totals

    seen = set()
    with path.open(encoding="utf-8", newline="") as file:
        for fight in csv.DictReader(file):
            if fight["fight_id"] in seen:
                continue
            seen.add(fight["fight_id"])

            time_parts = fight["time"].split(":")
            minutes = int(float(time_parts[0])) if time_parts and time_parts[0] else 0
            seconds = (
                int(float(time_parts[1]))
                if len(time_parts) > 1 and time_parts[1]
                else 0
            )
            completed = max(int(float(fight["round"])) - 1, 0) if fight["round"] else 0
            if (
                completed
                and "(" in fight["time_format"]
                and ")" in fight["time_format"]
            ):
                rounds_text = fight["time_format"].split("(", 1)[1].rstrip(")")
                rounds = [
                    int(float(value)) for value in rounds_text.split("-") if value
                ]
                minutes += sum(rounds[:completed])

            for side in ("red", "blue"):
                fighter_id = fight[side + "_id"]
                stats = totals.setdefault(
                    fighter_id,
                    {
                        "fights_sum": 0,
                        "oct_time_sum": 0,
                        "knockdowns": 0,
                        "takedowns": 0,
                    },
                )
                stats["fights_sum"] += 1
                stats["oct_time_sum"] += minutes + seconds / 60
                knockdowns = fight[side + "_knockdowns"]
                takedowns = fight[side + "_takedowns_landed"]
                stats["knockdowns"] += (
                    int(float(knockdowns)) if knockdowns not in ("", "---") else 0
                )
                stats["takedowns"] += (
                    int(float(takedowns)) if takedowns not in ("", "---") else 0
                )

    for stats in totals.values():
        stats["takedowns_per_fight"] = stats.pop("takedowns") / stats["fights_sum"]
        knockdowns = stats.pop("knockdowns")
        if stats["oct_time_sum"]:
            stats["knockdowns_per_15_mins"] = knockdowns / stats["oct_time_sum"] * 15
    return totals


def model_inputs(feature_names, red, blue, location):
    country = (location or "").rsplit(",", 1)[-1].strip()
    features = {"location_" + country: 1}
    for side, fighter in (("red", red), ("blue", blue)):
        stats = fighter.model_dump(exclude_none=True)
        fighter_id = stats.pop("fighter_id", None)
        if fighter_id:
            stats = {**fighter_history().get(fighter_id, {}), **stats}
        stance = stats.pop("stance", "")
        features[f"{side}_stance_{stance}"] = 1
        for name, value in stats.items():
            features[f"{side}_{name}"] = value

    for name in ("age", "height", "reach"):
        features[name + "_diff"] = features.get("red_" + name, math.nan) - features.get(
            "blue_" + name, math.nan
        )

    categories = ("location_", "red_stance_", "blue_stance_")
    return [
        features.get(name, 0 if name.startswith(categories) else math.nan)
        for name in feature_names
    ]


def win_probabilities(red, blue, location):
    model = load_model()
    inputs = model_inputs(model["feature_names"], red, blue, location)
    booster = DecisionTreeBooster()
    score = model["init_scores"]
    for tree in model["trees"]:
        score += model["learning_rate"] * booster.pred(inputs, tree)

    blue_percent = round(100 / (1 + math.exp(-score)), 2)
    return round(100 - blue_percent, 2), blue_percent
