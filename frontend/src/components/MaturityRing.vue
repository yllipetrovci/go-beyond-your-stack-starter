<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    value: number
    size?: number
    stroke?: number
    tone?: 'accent' | 'done' | 'brush' | 'learn' | 'muted'
  }>(),
  { size: 44, stroke: 5, tone: 'accent' },
)

const radius = computed(() => (props.size - props.stroke) / 2)
const circumference = computed(() => 2 * Math.PI * radius.value)
const offset = computed(() => {
  const clamped = Math.max(0, Math.min(1, props.value))
  return circumference.value * (1 - clamped)
})
const center = computed(() => props.size / 2)
const percent = computed(() => Math.round(Math.max(0, Math.min(1, props.value)) * 100))
</script>

<template>
  <svg
    class="ring"
    :class="tone"
    :width="size"
    :height="size"
    :viewBox="`0 0 ${size} ${size}`"
    role="img"
    :aria-label="`${percent}% complete`"
  >
    <circle
      class="track"
      :cx="center"
      :cy="center"
      :r="radius"
      fill="none"
      :stroke-width="stroke"
    />
    <circle
      class="value"
      :cx="center"
      :cy="center"
      :r="radius"
      fill="none"
      :stroke-width="stroke"
      stroke-linecap="round"
      :stroke-dasharray="circumference"
      :stroke-dashoffset="offset"
      :transform="`rotate(-90 ${center} ${center})`"
    />
    <text v-if="size >= 52" class="pct" :x="center" :y="center + 4" text-anchor="middle">
      {{ percent }}
    </text>
  </svg>
</template>

<style scoped>
.ring {
  display: block;
  overflow: visible;
}

.track {
  stroke: var(--line);
}

.value {
  stroke: var(--accent);
  transition: stroke-dashoffset 400ms ease-out;
}

.done .value {
  stroke: var(--done);
}

.brush .value {
  stroke: var(--brush);
}

.learn .value {
  stroke: var(--learn);
}

.muted .value {
  stroke: var(--faint);
}

.pct {
  fill: var(--ink);
  font-family: var(--font);
  font-size: 11px;
  font-weight: 700;
}
</style>
