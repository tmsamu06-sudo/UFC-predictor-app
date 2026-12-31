<script setup>
import {
  computed,
  nextTick,
  onMounted,
  onUnmounted,
  ref,
  shallowRef,
  watchEffect,
} from "vue";
import { readEvents } from "./fights.js";
import EventHeader from "./EventHeader.vue";
import FightView from "./FightView.vue";
import Arena from "./Arena.vue";

const api = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const events = shallowRef([]);
const loading = ref(true);
const refreshController = shallowRef(null);
const notice = ref("");
let noticeTimer;
const route = ref(location.hash);
const parts = computed(() => route.value.split("/"));
const event = computed(
  () => events.value.find((e) => e.id === parts.value[1]) || events.value[0],
);
const selected = computed(() =>
  event.value?.fights.find((f) => f.id === parts.value[2]),
);
const fight = computed(() => selected.value || event.value?.fights[0]);
const arena = ref(null);

async function savedEvents() {
  try {
    const response = await fetch(api + "/events");
    if (response.ok) return await response.text();
  } catch {}
  const source = await import("../../AI/data/master_upcoming.csv?raw");
  return source.default;
}

async function loadPredictions(list) {
  await Promise.all(
    list.flatMap((event) =>
      event.fights.map(async (fight) => {
        try {
          const response = await fetch(api + "/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              red: fight.fighters[0].predictionStats,
              blue: fight.fighters[1].predictionStats,
              location: fight.location,
            }),
          });
          if (!response.ok) return;
          const prediction = await response.json();
          const red = Number(prediction.red_win_probability);
          const blue = Number(prediction.blue_win_probability);
          if ([red, blue].every(Number.isFinite) && red >= 0 && blue >= 0) {
            fight.prediction = [red, blue];
          }
        } catch {}
      }),
    ),
  );
  return list;
}

async function refreshEvents() {
  if (refreshController.value) return;
  const controller = new AbortController();
  refreshController.value = controller;
  clearTimeout(noticeTimer);
  notice.value = "";
  try {
    const response = await fetch(api + "/events/refresh", {
      method: "POST",
      signal: controller.signal,
    });
    if (response.status === 409) {
      notice.value = "Events are already refreshing.";
      return;
    }
    if (!response.ok) throw new Error();
    const updated = await loadPredictions(readEvents(await response.text()));
    if (!updated.length) throw new Error();
    events.value = updated;
    notice.value = "Events updated.";
  } catch {
    notice.value = controller.signal.aborted
      ? "Refresh canceled."
      : "Could not refresh events. Please try again.";
  } finally {
    refreshController.value = null;
    noticeTimer = setTimeout(() => {
      notice.value = "";
    }, 5000);
  }
}

function cancelRefresh() {
  refreshController.value?.abort();
}

watchEffect(() => {
  document.title = selected.value
    ? selected.value.fighters.map((f) => f.name).join(" vs. ") + " · CageIQ"
    : (event.value?.label || "Arena") + " · CageIQ";
});

function showArena() {
  const list = arena.value?.$el;
  if (!list) return;
  list.focus({ preventScroll: true });
  list.scrollIntoView({ block: "start" });
}

function toTop() {
  window.scrollTo(0, 0);
}

async function navigate() {
  route.value = location.hash;
  await nextTick();
  if (parts.value[2] === "arena") showArena();
  else toTop();
}

onMounted(async () => {
  window.addEventListener("hashchange", navigate);
  try {
    let loaded = readEvents(await savedEvents());
    if (!loaded.length) {
      const source = await import("../../AI/data/master_upcoming.csv?raw");
      loaded = readEvents(source.default);
    }
    events.value = await loadPredictions(loaded);
  } catch {
    notice.value = "Could not load the saved events. Try refreshing.";
  } finally {
    loading.value = false;
  }
  await nextTick();
  if (parts.value[2] === "arena") showArena();
});
onUnmounted(() => {
  window.removeEventListener("hashchange", navigate);
  cancelRefresh();
  clearTimeout(noticeTimer);
});
</script>

<template>
  <EventHeader
    :events="events"
    :current="event"
    :loading="loading"
    :refreshing="!!refreshController"
    :notice="notice"
    @open="toTop"
    @refresh="refreshEvents"
    @cancel="cancelRefresh"
  />
  <main v-if="event">
    <FightView :key="fight.id" :event="event" :fight="fight" />
    <Arena
      ref="arena"
      :key="event.id"
      :event="event"
      :selected="selected"
      @open="toTop"
    />
  </main>
  <main v-else class="empty">
    {{
      loading ? "Loading events…" : "No upcoming fights have been announced."
    }}
  </main>
</template>
