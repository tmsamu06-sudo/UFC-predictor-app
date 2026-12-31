<script setup>
import { ref, watch, nextTick, onMounted, onUnmounted } from "vue";

const props = defineProps({
  events: Array,
  current: Object,
  loading: Boolean,
  refreshing: Boolean,
  notice: String,
});
defineEmits(["open", "refresh", "cancel"]);
const strip = ref(null);
const canGoBack = ref(false);
const canGoNext = ref(false);

function arrows() {
  const { scrollLeft, clientWidth, scrollWidth } = strip.value;
  canGoBack.value = scrollLeft > 1;
  canGoNext.value = scrollLeft + clientWidth < scrollWidth - 1;
}

function slide(direction) {
  const el = strip.value;
  const step = el.children[1].offsetLeft - el.children[0].offsetLeft;
  el.scrollBy({ left: step * direction });
}

async function reveal() {
  await nextTick();
  const el = strip.value;
  if (!el) return;
  const tab = el.querySelector("[aria-current]");
  if (
    tab.offsetLeft < el.scrollLeft ||
    tab.offsetLeft + tab.offsetWidth > el.scrollLeft + el.clientWidth
  ) {
    el.scrollLeft = tab.offsetLeft;
  }
  arrows();
}

watch(() => props.current, reveal);
onMounted(() => {
  reveal();
  window.addEventListener("resize", reveal);
});
onUnmounted(() => window.removeEventListener("resize", reveal));
</script>

<template>
  <header class="site-head">
    <div class="head-inner">
      <a
        href="#/"
        class="brand"
        aria-label="CageIQ – Arena"
        @click="$emit('open')"
      >
        <img src="/cage.svg" alt="" />
        <span>Cage<em>IQ</em></span>
      </a>
      <nav v-if="current" aria-label="Upcoming events">
        <button
          type="button"
          aria-label="Previous events"
          :disabled="!canGoBack"
          @click="slide(-1)"
        >
          <svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7" /></svg>
        </button>
        <div class="event-strip" ref="strip" @scroll.passive="arrows">
          <a
            v-for="event in events"
            :key="event.id"
            :href="'#/' + event.id"
            @click="$emit('open')"
            :aria-current="event.id === current.id ? 'page' : null"
            :title="event.name + ' · ' + event.fullDate"
          >
            <b>{{ event.label }}</b
            ><span>{{ event.shortDate }}</span>
          </a>
        </div>
        <button
          type="button"
          aria-label="Next events"
          :disabled="!canGoNext"
          @click="slide(1)"
        >
          <svg viewBox="0 0 24 24"><path d="m9 5 7 7-7 7" /></svg>
        </button>
      </nav>
      <div class="refresh-control">
        <button
          type="button"
          class="refresh-events"
          :disabled="loading || refreshing"
          :aria-busy="refreshing"
          :aria-label="refreshing ? 'Refreshing events' : 'Refresh events'"
          title="Refresh events"
          @click="$emit('refresh')"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path
              d="M20 10a8 8 0 0 0-13.7-3.7L4 9m0-5v5h5M4 14a8 8 0 0 0 13.7 3.7L20 15m0 5v-5h-5"
            />
          </svg>
          <span>{{ refreshing ? "Refreshing…" : "Refresh events" }}</span>
        </button>
        <button
          v-if="refreshing"
          type="button"
          class="cancel-refresh"
          aria-label="Cancel refresh"
          title="Cancel refresh"
          @click="$emit('cancel')"
        >
          <svg viewBox="0 0 16 16" aria-hidden="true" stroke-linecap="round">
            <path d="m3 3 10 10M13 3 3 13" />
          </svg>
        </button>
      </div>
      <p role="status" class="refresh-notice">{{ notice }}</p>
    </div>
  </header>
</template>
