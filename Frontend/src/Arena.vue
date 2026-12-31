<script setup>
import { computed, ref } from "vue";
import Portrait from "./Portrait.vue";

const props = defineProps({ event: Object, selected: Object });
defineEmits(["open"]);
const filter = ref("");
const cards = computed(() => [
  ...new Set(props.event.fights.map((f) => f.card).filter(Boolean)),
]);
const fights = computed(() =>
  props.event.fights.filter((f) => !filter.value || f.card === filter.value),
);
</script>

<template>
  <section class="arena" tabindex="-1" aria-labelledby="arena-title">
    <div class="arena-head">
      <div>
        <h2 id="arena-title">{{ event.name }}</h2>
        <p>
          {{ event.fullDate }} <span>·</span>
          {{ [event.venue, event.city].filter(Boolean).join(", ") }}
        </p>
      </div>
      <div
        v-if="cards.length > 1"
        class="filters"
        role="group"
        aria-label="Filter fights"
      >
        <button
          v-for="label in ['', ...cards]"
          :key="label"
          :aria-pressed="filter === label"
          @click="filter = label"
        >
          {{ label || "All fights" }}
        </button>
      </div>
    </div>
    <ol>
      <li v-for="fight in fights" :key="fight.id">
        <a
          class="bout"
          :href="'#/' + event.id + '/' + fight.id"
          :aria-current="selected?.id === fight.id ? 'true' : null"
          @click="$emit('open')"
        >
          <div
            v-for="(person, i) in fight.fighters"
            :key="person.name"
            class="competitor"
          >
            <div class="mini-photo"><Portrait :fighter="person" small /></div>
            <div class="identity">
              <b>{{ person.name }}</b>
              <span>{{ person.record }}</span>
            </div>
          </div>
          <div class="division">
            <b :class="{ 'main-label': fight.main }">{{
              fight.main ? "Main event" : "VS"
            }}</b>
            <span>{{ fight.weight }}</span>
          </div>
          <svg class="open-bout" viewBox="0 0 24 24">
            <path d="m9 5 7 7-7 7" />
          </svg>
        </a>
      </li>
    </ol>
  </section>
</template>
