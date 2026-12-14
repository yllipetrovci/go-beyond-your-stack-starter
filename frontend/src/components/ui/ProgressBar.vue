<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number
    label?: string
    thick?: boolean
  }>(),
  { thick: false },
)

const clamped = computed(() => Math.max(0, Math.min(100, Math.round(props.value))))
</script>

<template>
  <div
    class="bar"
    :class="{ thick }"
    role="progressbar"
    :aria-valuenow="clamped"
    aria-valuemin="0"
    aria-valuemax="100"
    :aria-label="label"
  >
    <span :style="{ width: `${clamped}%` }"></span>
  </div>
</template>

<style scoped>
.bar {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--bg-2);
}

.bar.thick {
  height: 11px;
}

.bar span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), #38BDF8);
  transition: width 500ms ease-out;
}
</style>
