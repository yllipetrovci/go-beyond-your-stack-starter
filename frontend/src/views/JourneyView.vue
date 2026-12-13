<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import BridgePanel from '../components/BridgePanel.vue'
import JourneyLine from '../components/JourneyLine.vue'
import MaturityRing from '../components/MaturityRing.vue'
import { advanceConcept, ApiError, getAnalysis } from '../api/client'
import { stackById } from '../lib/stacks'
import { loadJson } from '../lib/storage'
import type { Analysis, AnalysisConcept, ConceptStatus } from '../types/analysis'
import { maturityLabel, STATUS_LABEL } from '../types/analysis'
import type { ProfilePayload } from '../types/profile'

const props = defineProps<{
  analysisId: number
}>()

const emit = defineEmits<{
  edit: []
}>()

type Filter = 'all' | 'todo' | 'done' | 'skip'

const analysis = ref<Analysis | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')
const filter = ref<Filter>('all')
const selectedCode = ref<string | null>(null)
const notice = ref('')

const request = loadJson<ProfilePayload | null>('bridgeform.analysisRequest', null)

const visible = computed(() => (analysis.value?.concepts ?? []).filter((c) => !c.excluded))
const stack = computed(() =>
  analysis.value ? stackById(analysis.value.stack_id) : stackById('typescript'),
)
const goalTitle = computed(() => request?.goal.title ?? 'Your Terraform journey')

const summary = computed(() => analysis.value?.summary ?? null)
const doneCount = computed(
  () => visible.value.filter((c) => c.gap > 0 && c.progress >= 1).length,
)
const climbableCount = computed(() => visible.value.filter((c) => c.gap > 0).length)
const skippedCount = computed(() => visible.value.filter((c) => c.gap <= 0).length)

const selectedConcept = computed(
  () => visible.value.find((c) => c.code === selectedCode.value) ?? null,
)

const byCode = computed(() => new Map(visible.value.map((c) => [c.code, c])))
const nextConcept = computed(() => {
  return visible.value.find((concept) => {
    if (concept.progress >= 1) return false
    return concept.prerequisites.every((code) => (byCode.value.get(code)?.progress ?? 1) >= 1)
  })
})

const filtered = computed(() => {
  const items = visible.value
  if (filter.value === 'done') return items.filter((c) => c.progress >= 1)
  if (filter.value === 'skip') return items.filter((c) => c.gap <= 0)
  if (filter.value === 'todo') return items.filter((c) => c.gap > 0 && c.progress < 1)
  return items
})

watch(
  () => props.analysisId,
  (id) => void load(id),
  { immediate: true },
)

async function load(id: number): Promise<void> {
  state.value = 'loading'
  error.value = ''
  try {
    analysis.value = await getAnalysis(id)
    state.value = 'ready'
  } catch (cause) {
    error.value = messageFor(cause)
    state.value = 'error'
  }
}

async function advance(delta: number): Promise<void> {
  const current = analysis.value
  const concept = selectedConcept.value
  if (!current || !concept) return

  try {
    analysis.value = await advanceConcept(current.id, concept.code, delta)
    notice.value =
      delta > 0
        ? `${concept.title} moved to ${maturityLabel(concept.current_maturity + delta)}.`
        : `${concept.title} stepped back.`
    if ((concept.current_maturity + delta) >= concept.target_maturity) {
      selectedCode.value = null
    }
  } catch (cause) {
    notice.value = messageFor(cause)
  }
}

function open(concept: AnalysisConcept): void {
  selectedCode.value = concept.code
}

function statusTone(status: ConceptStatus): string {
  if (status === 'skip') return 'done'
  if (status === 'brushup') return 'brush'
  return 'learn'
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}
</script>

<template>
  <section class="view">
    <div v-if="state === 'loading'" class="state-card card">
      <div class="skeleton-head"></div>
      <div class="skeleton-line w80"></div>
      <div class="skeleton-line w60"></div>
    </div>

    <div v-else-if="state === 'error'" class="state-card card" role="alert">
      <p class="eyebrow">Journey unavailable</p>
      <h2 class="display">We could not load your journey.</h2>
      <p class="muted">{{ error }}</p>
      <div class="actions">
        <button class="btn primary" @click="load(analysisId)">Retry</button>
        <button class="btn ghost" @click="emit('edit')">Start over</button>
      </div>
    </div>

    <template v-else-if="analysis && summary">
      <header class="head">
        <div class="head-copy">
          <p class="eyebrow">Your journey · {{ goalTitle }}</p>
          <h1 class="display">
            Learn Terraform through {{ stack.label }}.
          </h1>
          <p class="lede">
            Your background already covers <b>{{ skippedCount }} of {{ summary.total_concepts }}</b>
            concepts. Follow the line, open a bridge when you reach it, and climb each dot toward its
            own target.
          </p>
        </div>

        <div class="head-side">
          <button class="pill accent" @click="emit('edit')">{{ stack.label }} · change</button>
          <div class="score">
            <span class="score-label">Overall maturity</span>
            <div class="score-value">
              <b>{{ summary.current_maturity }}</b>
              <span>/ {{ summary.target_maturity }}</span>
            </div>
            <span class="score-sub">started at {{ summary.start_maturity }}</span>
          </div>
        </div>
      </header>

      <section class="progress-card card">
        <div class="progress-head">
          <div>
            <p class="eyebrow">Progress</p>
            <p class="progress-title">
              {{ doneCount }} of {{ climbableCount }} concepts climbed
            </p>
          </div>
          <span class="pill accent">{{ summary.progress_pct }}%</span>
        </div>
        <div class="bar" role="progressbar" :aria-valuenow="summary.progress_pct" aria-valuemin="0" aria-valuemax="100">
          <span :style="{ width: `${summary.progress_pct}%` }"></span>
        </div>
        <div class="stats">
          <div class="stat"><b>{{ skippedCount }}</b><span>known already</span></div>
          <div class="stat"><b>{{ doneCount }}</b><span>climbed</span></div>
          <div class="stat"><b class="brush">{{ summary.brushup }}</b><span>brush-up</span></div>
          <div class="stat"><b class="learn">{{ summary.learn }}</b><span>to learn</span></div>
          <div class="stat"><b>{{ summary.remaining_minutes }}m</b><span>left</span></div>
        </div>
      </section>

      <section v-if="nextConcept" class="next card">
        <div class="next-ring">
          <MaturityRing :value="nextConcept.progress" :size="62" :stroke="6" tone="accent" />
        </div>
        <div class="next-copy">
          <p class="eyebrow">Next up</p>
          <h2>{{ nextConcept.title }}</h2>
          <p class="muted">{{ nextConcept.idea }}</p>
          <span v-if="nextConcept.anchor_label" class="pill">
            {{ stack.label }} anchor: {{ nextConcept.anchor_label }}
          </span>
        </div>
        <button class="btn primary" @click="open(nextConcept)">Open bridge →</button>
      </section>

      <section class="line-card card">
        <div class="line-head">
          <p class="eyebrow">The exact path</p>
          <span class="muted small">solid line = climbed · dashed = still ahead</span>
        </div>
        <JourneyLine :concepts="visible" @select="open" />
      </section>

      <p v-if="notice" class="notice" role="status">{{ notice }}</p>

      <section class="bank">
        <div class="bank-head">
          <div>
            <p class="eyebrow">Bridge bank</p>
            <h2 class="display small-display">Every concept, in your language.</h2>
          </div>
          <div class="filters" role="group" aria-label="Filter concepts">
            <button
              v-for="item in [
                { key: 'all', label: 'All' },
                { key: 'todo', label: 'To climb' },
                { key: 'done', label: 'Covered' },
                { key: 'skip', label: 'Skipped' },
              ] as const"
              :key="item.key"
              :class="{ on: filter === item.key }"
              :aria-pressed="filter === item.key"
              @click="filter = item.key"
            >
              {{ item.label }}
            </button>
          </div>
        </div>

        <div class="cards">
          <button
            v-for="concept in filtered"
            :key="concept.code"
            class="concept-card"
            :class="{ covered: concept.progress >= 1 }"
            @click="open(concept)"
          >
            <div class="card-top">
              <span class="code">{{ concept.code }} · {{ concept.domain }}</span>
              <MaturityRing
                :value="concept.progress"
                :size="38"
                :stroke="4"
                :tone="concept.progress >= 1 ? 'done' : concept.status === 'brushup' ? 'brush' : 'learn'"
              />
            </div>
            <h3>{{ concept.title }}</h3>
            <p class="card-idea">{{ concept.idea }}</p>
            <div class="card-meta">
              <span class="pill" :class="statusTone(concept.status)">{{ STATUS_LABEL[concept.status] }}</span>
              <span v-if="concept.anchor_label" class="anchor-label">{{ concept.anchor_label }}</span>
              <span v-else class="anchor-label none">new domain</span>
            </div>
          </button>
        </div>

        <p v-if="filtered.length === 0" class="empty-filter">Nothing here yet.</p>
      </section>
    </template>

    <BridgePanel
      :open="selectedConcept !== null"
      :concept="selectedConcept"
      :stack-id="analysis?.stack_id ?? 'typescript'"
      :stack-label="stack.label"
      :learner-notes="request?.notes ?? ''"
      @close="selectedCode = null"
      @advance="advance"
    />
  </section>
</template>

<style scoped>
.view {
  display: grid;
  gap: var(--space-5);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-5);
  flex-wrap: wrap;
}

.head-copy {
  display: grid;
  gap: var(--space-2);
  max-width: 720px;
}

.head h1 {
  font-size: clamp(30px, 4.4vw, 50px);
}

.lede {
  margin: 0;
  max-width: 62ch;
  color: var(--muted);
  font-size: 14.5px;
}

.lede b {
  color: var(--ink);
}

.head-side {
  display: grid;
  justify-items: end;
  gap: var(--space-3);
}

.head-side .pill {
  border: 1px solid #b6dcd4;
  cursor: pointer;
}

.score {
  display: grid;
  justify-items: end;
  gap: 1px;
}

.score-label {
  color: var(--faint);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.score-value b {
  font-family: var(--serif);
  font-size: 40px;
  font-weight: 500;
  letter-spacing: -0.03em;
}

.score-value span {
  color: var(--faint);
  font-size: 15px;
}

.score-sub {
  color: var(--faint);
  font-size: 11px;
}

.progress-card {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-5);
}

.progress-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
}

.progress-title {
  margin: 3px 0 0;
  font-size: 16px;
  font-weight: 600;
}

.bar {
  height: 9px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--bg-2);
}

.bar span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), #2f9e8f);
  transition: width 500ms ease-out;
}

.stats {
  display: flex;
  gap: var(--space-5);
  flex-wrap: wrap;
}

.stat {
  display: grid;
  gap: 1px;
}

.stat b {
  font-size: 19px;
  letter-spacing: -0.01em;
}

.stat b.brush {
  color: var(--brush);
}

.stat b.learn {
  color: var(--learn);
}

.stat span {
  color: var(--faint);
  font-size: 10px;
  letter-spacing: 0.07em;
  text-transform: uppercase;
}

.next {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-5);
  border-color: #b6dcd4;
  background: linear-gradient(120deg, var(--paper) 0%, var(--accent-soft) 140%);
}

.next-ring {
  flex: 0 0 auto;
}

.next-copy {
  display: grid;
  gap: 3px;
  flex: 1;
  min-width: 0;
}

.next-copy h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: 22px;
  font-weight: 500;
}

.next-copy p {
  margin: 0;
  font-size: 13px;
}

.next-copy .pill {
  justify-self: start;
  margin-top: 4px;
}

.line-card {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-4) var(--space-2);
}

.line-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.small {
  font-size: 11px;
}

.notice {
  margin: 0;
  padding: 10px 14px;
  border: 1px solid #b6dcd4;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 12.5px;
}

.bank {
  display: grid;
  gap: var(--space-3);
}

.bank-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.small-display {
  margin-top: 2px;
  font-size: 22px;
}

.filters {
  display: inline-flex;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--paper);
  overflow: hidden;
}

.filters button {
  padding: 7px 13px;
  border: 0;
  border-right: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 600;
}

.filters button:last-child {
  border-right: 0;
}

.filters button.on {
  background: var(--accent-soft);
  color: var(--accent-ink);
}

.cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.concept-card {
  display: grid;
  gap: 8px;
  padding: 15px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--paper);
  box-shadow: var(--shadow);
  text-align: left;
  transition: transform 150ms ease-out, border-color 150ms ease-out;
}

.concept-card:hover {
  transform: translateY(-2px);
  border-color: var(--accent);
}

.concept-card.covered {
  background: var(--paper-2);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
}

.code {
  color: var(--faint);
  font-family: var(--mono);
  font-size: 10px;
}

.concept-card h3 {
  margin: 0;
  font-size: 14.5px;
  line-height: 1.25;
}

.card-idea {
  display: -webkit-box;
  overflow: hidden;
  margin: 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.4;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}

.card-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 2px;
}

.card-meta .pill {
  padding: 2px 8px;
  font-size: 10px;
}

.anchor-label {
  overflow: hidden;
  color: var(--faint);
  font-size: 10.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.anchor-label.none {
  font-style: italic;
}

.empty-filter {
  margin: 0;
  padding: 20px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--muted);
  text-align: center;
  font-size: 12.5px;
}

.state-card {
  display: grid;
  justify-items: start;
  gap: var(--space-3);
  max-width: 560px;
  padding: var(--space-6);
}

.state-card h2 {
  font-size: 26px;
}

.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.skeleton-head {
  width: 60%;
  height: 26px;
  border-radius: 8px;
  background: var(--bg-2);
}

.skeleton-line {
  height: 12px;
  border-radius: 6px;
  background: var(--bg-2);
}

.skeleton-line.w80 {
  width: 80%;
}

.skeleton-line.w60 {
  width: 60%;
}

@media (max-width: 960px) {
  .cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 680px) {
  .cards {
    grid-template-columns: 1fr;
  }

  .next {
    flex-wrap: wrap;
  }
}
</style>
