<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'

import type { AnalysisConcept } from '../types/analysis'
import MaturityRing from './MaturityRing.vue'

const props = defineProps<{
  concepts: AnalysisConcept[]
}>()

const emit = defineEmits<{
  select: [concept: AnalysisConcept]
}>()

const scroller = ref<HTMLElement | null>(null)

const byCode = computed(() => new Map(props.concepts.map((c) => [c.code, c])))

function isDone(concept: AnalysisConcept): boolean {
  return concept.progress >= 1
}

function isAvailable(concept: AnalysisConcept): boolean {
  return concept.prerequisites.every((code) => {
    const prerequisite = byCode.value.get(code)
    return prerequisite ? isDone(prerequisite) : true
  })
}

const currentCode = computed(() => {
  const next = props.concepts.find((c) => !isDone(c) && isAvailable(c))
  return next?.code ?? null
})

function state(concept: AnalysisConcept): 'done' | 'current' | 'locked' | 'todo' {
  if (isDone(concept)) return 'done'
  if (concept.code === currentCode.value) return 'current'
  if (!isAvailable(concept)) return 'locked'
  return 'todo'
}

function tone(concept: AnalysisConcept): 'done' | 'brush' | 'learn' | 'muted' {
  if (isDone(concept)) return 'done'
  return concept.status === 'brushup' ? 'brush' : 'learn'
}

function connectorDone(index: number): boolean {
  const previous = props.concepts[index - 1]
  return previous ? isDone(previous) : false
}

onMounted(() => void centerCurrent('auto'))

watch(currentCode, () => void centerCurrent('smooth'))

async function centerCurrent(behavior: ScrollBehavior): Promise<void> {
  await nextTick()
  const container = scroller.value
  if (!container) return
  const station = container.querySelector<HTMLElement>('.station.current')
  if (!station) return
  const left = station.offsetLeft - (container.clientWidth - station.clientWidth) / 2
  container.scrollTo({ left: Math.max(0, left), behavior })
}
</script>

<template>
  <div ref="scroller" class="journey" role="list" aria-label="Your Terraform journey">
    <template v-for="(concept, index) in concepts" :key="concept.code">
      <span
        v-if="index > 0"
        class="connector"
        :class="{ done: connectorDone(index) }"
        aria-hidden="true"
      ></span>

      <div class="station" :class="state(concept)" role="listitem">
        <button
          class="dot"
          :class="[state(concept), concept.status]"
          :aria-label="`${concept.title}, ${concept.current_maturity} of ${concept.target_maturity}`"
          @click="emit('select', concept)"
        >
          <MaturityRing
            :value="concept.progress"
            :size="46"
            :stroke="5"
            :tone="tone(concept)"
          />
        </button>
        <span class="code">{{ concept.code }}</span>
        <span class="name">{{ concept.title }}</span>
        <span v-if="state(concept) === 'current'" class="here">you are here</span>
        <span v-else-if="state(concept) === 'locked'" class="lock">locked</span>
      </div>
    </template>
  </div>
</template>

<style scoped>
.journey {
  display: flex;
  align-items: flex-start;
  gap: 0;
  padding: 8px 4px 18px;
  overflow-x: auto;
  scrollbar-width: thin;
}

.connector {
  flex: 0 0 34px;
  height: 2px;
  margin-top: 24px;
  background: repeating-linear-gradient(
    to right,
    var(--line-strong) 0,
    var(--line-strong) 5px,
    transparent 5px,
    transparent 10px
  );
}

.connector.done {
  background: var(--accent);
}

.station {
  position: relative;
  display: grid;
  justify-items: center;
  gap: 3px;
  width: 92px;
  flex: 0 0 92px;
  text-align: center;
}

.dot {
  display: grid;
  place-items: center;
  padding: 0;
  border: 0;
  background: transparent;
  border-radius: 50%;
  transition: transform 150ms ease-out;
}

.dot:hover {
  transform: scale(1.08);
}

.station.locked .dot {
  opacity: 0.45;
}

.station.current .dot {
  filter: drop-shadow(0 0 0.55rem rgb(15 118 110 / 45%));
}

.code {
  color: var(--faint);
  font-family: var(--mono);
  font-size: 10px;
}

.name {
  display: -webkit-box;
  overflow: hidden;
  color: var(--muted);
  font-size: 10.5px;
  line-height: 1.25;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.station.current .name {
  color: var(--ink);
  font-weight: 600;
}

.here,
.lock {
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.here {
  color: var(--accent);
}

.lock {
  color: var(--faint);
}
</style>
