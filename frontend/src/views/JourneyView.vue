<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import BridgePanel from '../components/BridgePanel.vue'
import AgentChat from '../components/agent/AgentChat.vue'
import CurriculumList from '../components/journey/CurriculumList.vue'
import JourneyHeader from '../components/journey/JourneyHeader.vue'
import NextLessonCard from '../components/journey/NextLessonCard.vue'
import ProgressOverview from '../components/journey/ProgressOverview.vue'
import ErrorNotice from '../components/ui/ErrorNotice.vue'
import LoadingBlock from '../components/ui/LoadingBlock.vue'
import { ApiError, getAnalysis } from '../api/client'
import { ANALYSIS_KEY } from '../composables/useProfileDraft'
import { fetchGoalTrackPlan, type GoalTrackPlan } from '../lib/goalTracks'
import { isAvailable, isMastered, LEARNING_TRACKS, toCodeMap } from '../lib/lessons'
import { stackById } from '../lib/stacks'
import { loadJson } from '../lib/storage'
import type { Analysis, AnalysisConcept } from '../types/analysis'
import type { ProfilePayload } from '../types/profile'

const router = useRouter()

const analysis = ref<Analysis | null>(null)
const state = ref<'loading' | 'ready' | 'error'>('loading')
const error = ref('')
const selectedCode = ref<string | null>(null)
const notice = ref('')

const analysisId = loadJson<number | null>(ANALYSIS_KEY, null) ?? 0
const request = loadJson<ProfilePayload | null>('bridgeform.analysisRequest', null)

const visible = computed(() => (analysis.value?.concepts ?? []).filter((c) => !c.excluded))
const summary = computed(() => analysis.value?.summary ?? null)
const stack = computed(() =>
  analysis.value ? stackById(analysis.value.stack_id) : stackById('typescript'),
)
const goalTitle = computed(() => request?.goal.title ?? 'Your Terraform journey')

const byCode = computed(() => toCodeMap(visible.value))
const ordered = computed(() => visible.value)
const nextConcept = computed(
  () =>
    ordered.value.find(
      (concept) => !isMastered(concept) && isAvailable(concept, byCode.value),
    ) ?? null,
)
const queue = computed(() => {
  if (!nextConcept.value) return []
  const idx = ordered.value.findIndex((c) => c.code === nextConcept.value!.code)
  return ordered.value.slice(idx + 1).filter((c) => !isMastered(c)).slice(0, 6)
})

const climbable = computed(() => visible.value.filter((c) => c.gap > 0))
const doneCount = computed(() => climbable.value.filter(isMastered).length)

const learningModules = computed(() => {
  const modules = LEARNING_TRACKS.map((track) => ({
    ...track,
    concepts: visible.value.filter((concept) => concept.track === track.track),
  })).filter((module) => module.concepts.length > 0)
  const order = trackPlan.value?.order ?? []
  if (!order.length) return modules
  const rank = new Map(order.map((id, i) => [id, i]))
  return [...modules].sort(
    (a, b) => (rank.get(a.track) ?? 99) - (rank.get(b.track) ?? 99),
  )
})

const recommendedTrack = computed(() => trackPlan.value?.order[0] ?? null)
const trackReasons = computed<Record<string, string>>(() => {
  const entries = Object.entries(trackPlan.value?.byTrack ?? {}).map(
    ([id, item]) => [id, item.reason] as const,
  )
  return Object.fromEntries(entries)
})

const selectedConcept = computed(
  () => visible.value.find((c) => c.code === selectedCode.value) ?? null,
)
const selectedLocked = computed(
  () => selectedConcept.value !== null && !isAvailable(selectedConcept.value, byCode.value),
)

const chatOpen = ref(false)
const chatConcept = ref<AnalysisConcept | null>(null)

function askAgent(concept: AnalysisConcept | null): void {
  chatConcept.value = concept
  chatOpen.value = true
}

onMounted(() => void load(analysisId))

const trackPlan = ref<GoalTrackPlan | null>(null)

async function load(id: number): Promise<void> {
  state.value = 'loading'
  error.value = ''
  try {
    analysis.value = await getAnalysis(id)
    state.value = 'ready'
    void loadTrackPlan()
  } catch (cause) {
    error.value = messageFor(cause)
    state.value = 'error'
  }
}

async function loadTrackPlan(): Promise<void> {
  if (!analysis.value) return
  trackPlan.value = await fetchGoalTrackPlan(
    request?.goal.id ?? 'aws-foundations',
    request?.goal.title ?? '',
    analysis.value.stack_id,
    request?.notes ?? '',
  )
}

function onAdvanced(payload: { analysis: Analysis; message: string }): void {
  analysis.value = payload.analysis
  notice.value = payload.message

  const concept = selectedConcept.value
  if (!concept || !isMastered(concept)) return
  selectedCode.value = null
}

function open(concept: AnalysisConcept): void {
  selectedCode.value = concept.code
  notice.value = ''
}

function continueNext(): void {
  if (nextConcept.value) open(nextConcept.value)
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}

function goToExperience(): void {
  void router.push({ name: 'experience' })
}
</script>

<template>
  <section class="view">
    <LoadingBlock v-if="state === 'loading'" :rows="4" title />

    <div v-else-if="state === 'error'" class="state">
      <ErrorNotice :message="error" retry-label="Retry" @retry="load(analysisId)">
        <div class="state-actions">
          <button class="btn primary" @click="load(analysisId)">Retry</button>
          <button class="btn ghost" @click="goToExperience">Start over</button>
        </div>
      </ErrorNotice>
    </div>

    <template v-else-if="analysis && summary">
      <JourneyHeader
        :goal-title="goalTitle"
        :stack-label="stack.label"
        :done-count="doneCount"
        :total-count="climbable.length"
        :remaining-minutes="summary.remaining_minutes"
        :progress-pct="summary.progress_pct"
        :next-title="nextConcept?.title ?? null"
        @continue="continueNext"
      />

      <p v-if="notice" class="notice" role="status">{{ notice }}</p>

      <div class="learn-layout">
        <div class="main-col">
          <CurriculumList
            :modules="learningModules"
            :next-code="nextConcept?.code ?? null"
            :recommended-track="recommendedTrack"
            :track-reasons="trackReasons"
            :goal-title="goalTitle"
            @select="open"
          />
        </div>

        <aside class="side-col" aria-label="Learning sidebar">
          <NextLessonCard
            :concept="nextConcept"
            :stack-label="stack.label"
            :queue="queue"
            @open="open"
          />
          <ProgressOverview
            :summary="summary"
            :done-count="doneCount"
            :total-count="climbable.length"
          />
          <section class="card how" aria-label="How progress works">
            <p class="eyebrow">How progress works</p>
            <ol>
              <li><b>1 · Learn</b> — read the bridge in your stack's language.</li>
              <li><b>2 · Boundary</b> — learn where the analogy breaks.</li>
              <li><b>3 · Check</b> — pass the short test to unlock the next lesson.</li>
            </ol>
          </section>
        </aside>
      </div>

      <BridgePanel
        :open="selectedConcept !== null"
        :concept="selectedConcept"
        :analysis-id="analysis.id"
        :stack-id="analysis.stack_id"
        :stack-label="stack.label"
        :learner-notes="request?.notes ?? ''"
        :locked="selectedLocked"
        @close="selectedCode = null"
        @advanced="onAdvanced"
        @ask="askAgent"
      />

      <button
        v-if="!chatOpen"
        class="ask-fab"
        aria-label="Ask the learning assistant"
        @click="askAgent(null)"
      >
        ✦ Ask
      </button>

      <AgentChat
        :open="chatOpen"
        :analysis-id="analysis.id"
        :stack-label="stack.label"
        :concept="chatConcept"
        @close="chatOpen = false"
      />
    </template>
  </section>
</template>

<style scoped>
.view {
  display: grid;
  gap: var(--space-4);
}

.learn-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: var(--space-4);
  align-items: start;
}

.main-col {
  display: grid;
  gap: var(--space-4);
  min-width: 0;
}

.side-col {
  display: grid;
  gap: var(--space-3);
  position: sticky;
  top: 84px;
}

.state {
  max-width: 560px;
}

.state-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.notice {
  margin: 0;
  padding: 10px 14px;
  border: 1px solid #BFDBFE;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 12.5px;
}

.how {
  padding: var(--space-4);
  display: grid;
  gap: 8px;
}

.how ol {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 6px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

.how b {
  color: var(--ink);
}

.ask-fab {
  position: fixed;
  right: 22px;
  bottom: 22px;
  z-index: 45;
  padding: 13px 20px;
  border: 0;
  border-radius: 999px;
  background: var(--accent);
  color: #fff;
  font-size: 14px;
  font-weight: 800;
  box-shadow: 0 14px 34px -10px rgb(24 101 242 / 55%);
  transition: transform 150ms ease-out;
}

.ask-fab:hover {
  transform: translateY(-2px);
}

@media (max-width: 1020px) {
  .learn-layout {
    grid-template-columns: 1fr;
  }

  .side-col {
    position: static;
  }
}
</style>
