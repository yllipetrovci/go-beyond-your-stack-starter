<script setup lang="ts">
import { computed, ref } from 'vue'

import FilterTabs from '../ui/FilterTabs.vue'
import SearchField from '../ui/SearchField.vue'
import EmptyState from '../ui/EmptyState.vue'
import LessonRow from './LessonRow.vue'
import ProgressBar from '../ui/ProgressBar.vue'
import type { AnalysisConcept } from '../../types/analysis'
import { isAvailable, isMastered, moduleProgress, toCodeMap, unmetPrerequisites } from '../../lib/lessons'

export interface CurriculumModule {
  track: string
  title: string
  detail: string
  icon: string
  concepts: AnalysisConcept[]
}

const props = defineProps<{
  modules: CurriculumModule[]
  nextCode: string | null
  recommendedTrack?: string | null
  trackReasons?: Record<string, string>
  goalTitle?: string
}>()

const emit = defineEmits<{
  select: [concept: AnalysisConcept]
}>()

const filter = ref<'all' | 'todo' | 'done'>('all')
const query = ref('')
const collapsed = ref<Record<string, boolean>>({})

const all = computed(() => props.modules.flatMap((m) => m.concepts))
const byCode = computed(() => toCodeMap(all.value))

const tabs = computed(() => [
  { key: 'all', label: 'All lessons', count: all.value.length },
  {
    key: 'todo',
    label: 'Up next & to do',
    count: all.value.filter((c) => !isMastered(c)).length,
  },
  { key: 'done', label: 'Mastered', count: all.value.filter(isMastered).length },
])

function stateOf(concept: AnalysisConcept): 'done' | 'current' | 'ready' | 'locked' {
  if (isMastered(concept)) return 'done'
  if (concept.code === props.nextCode) return 'current'
  if (!isAvailable(concept, byCode.value)) return 'locked'
  return 'ready'
}

function lockedBy(concept: AnalysisConcept): string[] {
  return unmetPrerequisites(concept, byCode.value).map((c) => c.title)
}

function visibleConcepts(concepts: AnalysisConcept[]): AnalysisConcept[] {
  const term = query.value.trim().toLowerCase()
  return concepts.filter((concept) => {
    const state = stateOf(concept)
    if (filter.value === 'done' && state !== 'done') return false
    if (filter.value === 'todo' && state === 'done') return false
    if (!term) return true
    return [concept.code, concept.title, concept.idea, concept.anchor_label ?? '']
      .join(' ')
      .toLowerCase()
      .includes(term)
  })
}

function toggle(track: string): void {
  collapsed.value = { ...collapsed.value, [track]: !collapsed.value[track] }
}
</script>

<template>
  <section class="curriculum" aria-label="Course curriculum">
    <div class="head">
      <div>
        <p class="eyebrow">Learning tracks · security, scale, cost and more</p>
        <h2 class="display">Your path, track by track.</h2>
        <p class="muted">Four themed tracks. Lessons still unlock in order — a lesson counts only after you pass its check.</p>
      </div>
      <div class="tools">
        <SearchField v-model="query" placeholder="Search lessons — try state, VPC, plan" label="Search lessons" />
        <FilterTabs v-model="filter" :options="tabs" label="Filter lessons" />
      </div>
    </div>

    <div v-for="module in modules" :key="module.track" class="module card">
      <button class="mhead" :aria-expanded="!collapsed[module.track]" @click="toggle(module.track)">
        <span class="mnum" aria-hidden="true">{{ module.icon || '·' }}</span>
        <span class="mtitle">
          <b>{{ module.title }}</b>
          <span class="muted small">{{ module.detail }}</span>
          <span v-if="module.track === props.recommendedTrack && props.trackReasons?.[module.track]" class="why">
            ★ For {{ props.goalTitle ?? 'your goal' }}: {{ props.trackReasons[module.track] }}
          </span>
        </span>
        <span class="mstat">
          <span v-if="module.track === props.recommendedTrack" class="rec">★ Start here</span>
          <span class="muted small">{{ moduleProgress(module.concepts).done }}/{{ moduleProgress(module.concepts).total }}</span>
          <ProgressBar :value="moduleProgress(module.concepts).pct" :label="`${module.title} progress`" />
        </span>
        <span class="chev" aria-hidden="true">{{ collapsed[module.track] ? '›' : '⌄' }}</span>
      </button>

      <ol v-show="!collapsed[module.track]" class="lessons">
        <LessonRow
          v-for="(concept, i) in visibleConcepts(module.concepts)"
          :key="concept.code"
          :concept="concept"
          :index="i"
          :state="stateOf(concept)"
          :locked-by="lockedBy(concept)"
          @select="emit('select', $event)"
        />
        <li v-if="visibleConcepts(module.concepts).length === 0" class="empty">
          <EmptyState message="No lessons in this section match your filter." />
        </li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
.curriculum {
  display: grid;
  gap: var(--space-3);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.head h2 {
  margin-top: 2px;
  font-size: 24px;
}

.head .muted {
  margin: 4px 0 0;
  max-width: 62ch;
  font-size: 12.5px;
}

.tools {
  display: grid;
  gap: var(--space-2);
  justify-items: end;
}

.tools :deep(.search) {
  width: min(340px, 80vw);
}

.module {
  overflow: hidden;
  padding: 0;
}

.mhead {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: 14px 16px;
  border: 0;
  background: var(--paper-2);
  border-bottom: 1px solid var(--line);
  text-align: left;
}

.mnum {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border-radius: 10px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 12px;
  font-weight: 800;
}

.mtitle {
  display: grid;
  gap: 0;
  flex: 1;
  min-width: 0;
}

.mtitle b {
  font-size: 14.5px;
}

.small {
  font-size: 11.5px;
}

.why {
  color: var(--accent-ink);
  font-size: 11.5px;
  font-weight: 600;
}

.rec {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--accent);
  color: #fff;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.mstat {
  display: grid;
  gap: 5px;
  flex: 0 0 180px;
  text-align: right;
}

.chev {
  color: var(--faint);
  font-size: 18px;
}

.lessons {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: var(--space-3);
  list-style: none;
}

.empty {
  list-style: none;
}

@media (max-width: 680px) {
  .tools {
    justify-items: stretch;
    width: 100%;
  }

  .tools :deep(.search) {
    width: 100%;
  }

  .mstat {
    display: none;
  }
}
</style>
