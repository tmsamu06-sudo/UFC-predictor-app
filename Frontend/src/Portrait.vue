<script setup>
import { ref, watch } from "vue";

const props = defineProps({ fighter: Object, small: Boolean });
const source = ref("");

watch(
  () => props.fighter.photo,
  (url, _, cleanup) => {
    source.value = url;
    if (props.small || !url || navigator.connection?.saveData) return;
    const original = url.replace(
      /^(https:\/\/(?:www\.)?ufc\.com\/images\/)styles\/[^/]+\/s3\/([^?]+).*$/,
      "$1$2",
    );
    if (original === url) return;

    const photo = new Image();
    let current = true;
    cleanup(() => {
      current = false;
    });
    photo.src = original;
    photo
      .decode()
      .then(() => {
        if (current) source.value = original;
      })
      .catch(() => {});
  },
  { immediate: true },
);
</script>

<template>
  <img
    v-if="source"
    :src="source"
    :alt="fighter.name"
    :loading="small ? 'lazy' : 'eager'"
    :fetchpriority="small ? 'auto' : 'high'"
    class="portrait"
    @error="source = ''"
  />
  <svg
    v-else
    class="portrait alternate"
    viewBox="0 0 185 245"
    role="img"
    :aria-label="fighter.name + ' – photo unavailable'"
  >
    <path
      d="M5 245 7 154Q8 136 30 130L65 117 72 109 73 95Q66 92 63 77L58 74Q52 55 57 54L61 55C55 28 68 10 92 10S129 28 123 55L127 54Q132 55 126 74L121 77Q118 92 111 95L112 109 119 117 154 130Q176 136 177 154L180 245Z"
    />
  </svg>
</template>
