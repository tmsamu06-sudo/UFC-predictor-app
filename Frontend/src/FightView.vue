<script setup>
import { computed, ref, onMounted, onUnmounted } from "vue";
import Portrait from "./Portrait.vue";

const props = defineProps({ event: Object, fight: Object });

function fightLink(step) {
  const { id, fights } = props.event;
  const index = fights.indexOf(props.fight);
  const target = fights[(index + step + fights.length) % fights.length];
  return "#/" + id + "/" + target.id;
}

function onArrowKey(event) {
  if (
    props.event.fights.length < 2 ||
    event.defaultPrevented ||
    event.altKey ||
    event.ctrlKey ||
    event.metaKey ||
    event.shiftKey
  )
    return;
  if (event.target !== document.body && !event.target.closest(".fight-arrow"))
    return;
  if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
  event.preventDefault();
  location.hash = fightLink(event.key === "ArrowLeft" ? -1 : 1);
}

const directions = [
  { step: -1, side: "previous", label: "Previous fight", key: "ArrowLeft" },
  { step: 1, side: "next", label: "Next fight", key: "ArrowRight" },
];
const swipeStep = ref(0);
let swipeStart = null;

function resetSwipe() {
  swipeStart = null;
  swipeStep.value = 0;
}

function startSwipe(event) {
  resetSwipe();
  if (
    props.event.fights.length < 2 ||
    event.touches.length !== 1 ||
    event.target.closest("a, button")
  )
    return;
  const { clientX, clientY } = event.touches[0];
  swipeStart = { x: clientX, y: clientY };
}

function trackSwipe(event) {
  if (!swipeStart) return;
  if (event.touches.length > 1) return resetSwipe();
  const { clientX, clientY } = event.changedTouches[0];
  const dx = clientX - swipeStart.x;
  const dy = clientY - swipeStart.y;
  if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) return resetSwipe();
  swipeStep.value =
    Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy) * 1.5
      ? -Math.sign(dx)
      : 0;
}

function endSwipe(event) {
  trackSwipe(event);
  if (swipeStep.value) location.hash = fightLink(swipeStep.value);
  resetSwipe();
}

const names = ref([]);
const expanded = ref(false);
const rows = [
  ["height", "Height (cm)"],
  ["reach", "Reach (cm)"],
  ["strikes", "Sig. strikes / min", "number"],
  ["precision", "Striking accuracy", "%"],
  ["defense", "Takedown defense", "%"],
];
const extraRows = [
  ["absorbed", "Absorbed / min", "number"],
  ["strikeDefense", "Striking defense", "%"],
  ["takedowns", "Takedowns / 15 min", "number"],
  ["takedownAccuracy", "Takedown accuracy", "%"],
  ["submissions", "Sub. attempts / 15 min", "number"],
];

function format(value, unit) {
  if (value == null) return "–";
  if (unit === "number") return value.toFixed(2);
  return value + (unit || "");
}

function better(key, index) {
  const value = props.fight.fighters[index][key];
  const other = props.fight.fighters[1 - index][key];
  return (
    value != null &&
    other != null &&
    (key === "absorbed" ? value < other : value > other)
  );
}

const percentages = computed(
  () => props.fight.prediction || props.fight.fighters.map((f) => f.rate),
);
const winner = computed(() => {
  const p = props.fight.prediction;
  if (!p || p[0] === p[1]) return -1;
  return p[0] > p[1] ? 0 : 1;
});

function fitNames() {
  for (const el of names.value) {
    const width = el.parentElement.clientWidth - el.offsetHeight * 0.11;
    el.style.setProperty("--fit", Math.min(1, width / el.offsetWidth));
  }
}
let observer;
onMounted(() => {
  window.addEventListener("keydown", onArrowKey);
  fitNames();
  observer = new ResizeObserver(fitNames);
  for (const el of names.value) {
    observer.observe(el.parentElement);
    observer.observe(el);
  }
});
onUnmounted(() => {
  window.removeEventListener("keydown", onArrowKey);
  observer.disconnect();
});
</script>

<template>
  <article
    class="match"
    :aria-label="fight.fighters.map((f) => f.name).join(' vs. ')"
  >
    <div
      class="stage"
      :class="{ swipeable: event.fights.length > 1 }"
      @touchstart.passive="startSwipe"
      @touchmove.passive="trackSwipe"
      @touchend.passive="endSwipe"
      @touchcancel.passive="resetSwipe"
    >
      <div class="wing left"></div>
      <div class="wing right"></div>
      <nav v-if="event.fights.length > 1" aria-label="Fight navigation">
        <a
          v-for="direction in directions"
          :key="direction.step"
          class="fight-arrow"
          :class="[direction.side, { swiping: swipeStep === direction.step }]"
          :href="fightLink(direction.step)"
          :aria-label="direction.label"
          :title="direction.label"
          :aria-keyshortcuts="direction.key"
        >
          <svg viewBox="0 0 24 40" aria-hidden="true">
            <path d="M21 2 3 20l18 18" />
          </svg>
        </a>
      </nav>
      <h1 class="fight-title">
        <span class="event-tag"
          ><span>{{ event.label }}</span></span
        >
        <span
          >{{ fight.main ? "Main event" : fight.card || "Bout" }} ·
          {{ fight.weight }}</span
        >
      </h1>
      <div
        v-for="(fighter, i) in fight.fighters"
        :key="fighter.name"
        class="side"
        :class="i ? 'blue' : 'red'"
      >
        <div class="photo"><Portrait :fighter="fighter" /></div>
        <div class="fighter-title">
          <div class="given" v-if="fighter.given">{{ fighter.given }}</div>
          <div class="surname">
            <span ref="names">{{ fighter.surname }}</span>
          </div>
          <div class="record" aria-label="Wins, losses, draws">
            {{ fighter.record }}
          </div>
        </div>
        <div v-if="winner === i" class="winner" aria-label="Predicted winner">
          <div class="winner-tag">
            <svg viewBox="0 0 36 30">
              <path d="m2 8 9 6 7-11 7 11 9-6-4 18H6Z" />
            </svg>
            Winner
          </div>
          <div class="ai-tag">
            AI
            <svg viewBox="0 0 26 26">
              <rect x="5" y="5" width="16" height="16" rx="2" />
              <path
                d="M9 1v3m4-3v3m4-3v3M9 22v3m4-3v3m4-3v3M1 9h3m-3 4h3m-3 4h3M22 9h3m-3 4h3m-3 4h3"
              />
              <circle cx="13" cy="13" r="2" fill="currentColor" />
            </svg>
          </div>
        </div>
      </div>

      <div class="versus" aria-hidden="true">VS</div>
      <div class="stats">
        <dl class="stats-rows" :key="expanded">
          <div
            v-for="[key, label, unit] in expanded ? extraRows : rows"
            :key="key"
            class="stat"
          >
            <dt>{{ label }}</dt>
            <dd v-for="(fighter, i) in fight.fighters" :key="i">
              <span :class="{ better: better(key, i) }">{{
                format(fighter[key], unit)
              }}</span>
            </dd>
          </div>
        </dl>
        <button
          type="button"
          class="stats-toggle"
          @click="expanded = !expanded"
          :aria-pressed="expanded"
        >
          {{ expanded ? "Basic stats" : "More stats" }}
          <svg viewBox="0 0 20 20">
            <path
              :d="expanded ? 'M17 10H3m6-6-6 6 6 6' : 'M3 10h14m-6-6 6 6-6 6'"
            />
          </svg>
        </button>
      </div>

      <section class="comparison" :class="{ predicted: fight.prediction }">
        <div class="comparison-title">
          <b>{{ format(percentages[0], "%") }}</b>
          <h2>{{ fight.prediction ? "AI prediction" : "Win rate" }}</h2>
          <b>{{ format(percentages[1], "%") }}</b>
        </div>
        <div class="meter" aria-hidden="true">
          <div
            v-for="(value, i) in percentages"
            :key="i"
            class="track"
            :style="fight.prediction ? { flex: value } : {}"
          >
            <div
              :style="{ width: fight.prediction ? '100%' : (value || 0) + '%' }"
            ></div>
          </div>
        </div>
      </section>
    </div>
  </article>
</template>
