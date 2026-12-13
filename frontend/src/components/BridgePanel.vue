<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'

import { ApiError, agentExplain, agentQuiz, getBridge } from '../api/client'
import type { AgentBridge, AgentMode, Quiz } from '../types/agent'
import type { AnalysisConcept } from '../types/analysis'
import { maturityLabel } from '../types/analysis'
import type { ConceptBridge } from '../types/concept'
import MaturityRing from './MaturityRing.vue'

const props = defineProps<{
  concept: AnalysisConcept | null
  stackId: string
  stackLabel: string
  learnerNotes: string
  open: boolean
}>()

const emit = defineEmits<{
  close: []
  advance: [delta: number]
}>()

type Tab = 'bridge' | 'boundary' | 'check'

const tab = ref<Tab>('bridge')
const bridge = ref<ConceptBridge | null>(null)
const loading = ref(false)
const error = ref('')

const agent = ref<AgentBridge | null>(null)
const agentLoading = ref(false)
const agentError = ref('')

const quiz = ref<Quiz | null>(null)
const quizMode = ref<AgentMode | null>(null)
const quizLoading = ref(false)
const quizError = ref('')
const selected = ref<number | null>(null)

const progressPercent = computed(() =>
  props.concept ? Math.round(props.concept.progress * 100) : 0,
)
const canAdvance = computed(
  () => props.concept !== null && props.concept.current_maturity < props.concept.target_maturity,
)
const modeLabel = computed(() => {
  if (quizMode.value === 'llm') return 'Agent-written check'
  if (quizMode.value === 'fallback') return 'Curated check · agent offline'
  return 'Check'
})

watch(
  () => props.concept?.code,
  (code) => {
    if (!code) return
    tab.value = 'bridge'
    selected.value = null
    void loadBridge(code)
    void loadQuiz(code)
    agent.value = null
    agentError.value = ''
  },
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.open) emit('close')
}

async function loadBridge(code: string): Promise<void> {
  loading.value = true
  error.value = ''
  bridge.value = null
  try {
    bridge.value = await getBridge(code, props.stackId)
  } catch (cause) {
    error.value = messageFor(cause)
  } finally {
    loading.value = false
  }
}

async function loadQuiz(code: string): Promise<void> {
  quizLoading.value = true
  quizError.value = ''
  quiz.value = null
  quizMode.value = null
  try {
    const response = await agentQuiz(code, props.stackId)
    quiz.value = response.quiz
    quizMode.value = response.mode
  } catch (cause) {
    quizError.value = messageFor(cause)
  } finally {
    quizLoading.value = false
  }
}

async function askAgent(): Promise<void> {
  if (!props.concept || agentLoading.value) return
  agentLoading.value = true
  agentError.value = ''
  try {
    const response = await agentExplain(props.concept.code, props.stackId, props.learnerNotes)
    agent.value = response
    if (response.quiz) {
      quiz.value = response.quiz
      quizMode.value = response.mode
      selected.value = null
    }
  } catch (cause) {
    agentError.value = messageFor(cause)
  } finally {
    agentLoading.value = false
  }
}

function answer(index: number): void {
  if (selected.value !== null) return
  selected.value = index
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}
</script>

<template>
  <Transition name="fade">
    <div v-if="open" class="overlay" @click.self="emit('close')">
      <aside class="panel" role="dialog" aria-modal="true" :aria-label="concept?.title ?? 'Bridge'">
        <template v-if="concept">
          <header class="panel-head">
            <div>
              <p class="eyebrow">{{ concept.code }} · {{ concept.domain }}</p>
              <h2 class="display">{{ concept.title }}</h2>
            </div>
            <button class="close" aria-label="Close" @click="emit('close')">×</button>
          </header>

          <div class="maturity">
            <MaturityRing :value="concept.progress" :size="58" :stroke="6" tone="accent" />
            <div class="maturity-copy">
              <b>{{ concept.current_maturity }} / {{ concept.target_maturity }}</b>
              <span>{{ maturityLabel(concept.current_maturity) }} now · goal: {{ maturityLabel(concept.target_maturity) }}</span>
              <span class="maturity-sub">Started at {{ concept.start_maturity }} thanks to your background · {{ progressPercent }}% climbed</span>
            </div>
          </div>

          <nav class="tabs" role="tablist" aria-label="Bridge sections">
            <button
              v-for="item in [
                { key: 'bridge', label: 'The bridge' },
                { key: 'boundary', label: 'Where it breaks' },
                { key: 'check', label: 'Check' },
              ] as const"
              :key="item.key"
              role="tab"
              :aria-selected="tab === item.key"
              :class="{ on: tab === item.key }"
              @click="tab = item.key"
            >
              {{ item.label }}
            </button>
          </nav>

          <div class="body">
            <div v-if="loading" class="skeleton">
              <span></span><span></span><span></span>
            </div>

            <div v-else-if="error" class="inline-error" role="alert">
              <p>{{ error }}</p>
              <button class="btn" @click="concept && loadBridge(concept.code)">Retry</button>
            </div>

            <template v-else-if="bridge">
              <section v-if="tab === 'bridge'" class="section">
                <p class="idea">{{ bridge.idea }}</p>

                <div v-if="bridge.anchor" class="anchor">
                  <div class="anchor-head">
                    <span class="pill accent">In your {{ stackLabel }}</span>
                    <b>{{ bridge.anchor.label }}</b>
                  </div>
                  <pre class="snippet"><code>{{ bridge.anchor.snippet }}</code></pre>
                  <p class="note">{{ bridge.anchor.note }}</p>
                </div>

                <p v-else-if="bridge.plain" class="plain">{{ bridge.plain }}</p>
                <p v-else class="plain">
                  No clean translation into {{ stackLabel }} for this one. That is worth knowing: you are
                  learning genuinely new ground.
                </p>

                <div v-if="agent?.personalized" class="agent-note">
                  <span class="pill" :class="agent.mode === 'llm' ? 'accent' : 'brush'">
                    {{ agent.mode === 'llm' ? 'Agent' : 'Agent offline · curated' }}
                  </span>
                  <p>{{ agent.personalized }}</p>
                </div>
                <p v-else-if="agent?.mode === 'fallback'" class="agent-note fallback">
                  <span class="pill brush">Agent offline</span>
                  Showing the curated bridge. <span v-if="agent.error">{{ agent.error }}</span>
                </p>
                <p v-if="agentError" class="inline-error small" role="alert">{{ agentError }}</p>

                <button class="btn agent-btn" :disabled="agentLoading" @click="askAgent">
                  {{ agentLoading ? 'Thinking…' : '✦ Personalize with the agent' }}
                </button>
              </section>

              <section v-else-if="tab === 'boundary'" class="section">
                <div class="boundary">
                  <p class="eyebrow">Where the analogy stops</p>
                  <p>{{ bridge.boundary }}</p>
                </div>
                <p class="hint">
                  The bridge gets you moving. The boundary is what you actually have to learn — knowing
                  it stops you from misusing Terraform later.
                </p>
              </section>

              <section v-else class="section">
                <p class="eyebrow">{{ modeLabel }}</p>
                <div v-if="quizLoading" class="skeleton">
                  <span></span><span></span><span></span>
                </div>
                <div v-else-if="quizError" class="inline-error" role="alert">
                  <p>{{ quizError }}</p>
                  <button class="btn" @click="concept && loadQuiz(concept.code)">Retry</button>
                </div>
                <template v-else-if="quiz">
                  <p class="question">{{ quiz.question }}</p>
                  <div class="options">
                    <button
                      v-for="(option, index) in quiz.options"
                      :key="option"
                      class="option"
                      :class="{
                        correct: selected !== null && index === quiz.answer,
                        wrong: selected !== null && index === selected && index !== quiz.answer,
                      }"
                      :disabled="selected !== null"
                      @click="answer(index)"
                    >
                      <span class="letter">{{ String.fromCharCode(65 + index) }}</span>
                      {{ option }}
                    </button>
                  </div>
                  <p v-if="selected !== null" class="feedback" role="status">
                    <b>{{ selected === quiz.answer ? 'Nailed it.' : 'Not quite.' }}</b>
                    {{ quiz.explanation }}
                  </p>
                </template>
              </section>
            </template>
          </div>

          <footer class="panel-foot">
            <button class="btn ghost" :disabled="!canAdvance" @click="emit('advance', concept.target_maturity - concept.current_maturity)">
              I already know this
            </button>
            <div class="advance">
              <button class="btn ghost" :disabled="concept.current_maturity <= concept.start_maturity" @click="emit('advance', -1)">
                −
              </button>
              <button class="btn primary" :disabled="!canAdvance" @click="emit('advance', 1)">
                Mark progress +1
              </button>
            </div>
          </footer>
        </template>
      </aside>
    </div>
  </Transition>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: flex;
  justify-content: flex-end;
  background: rgb(36 31 24 / 38%);
  backdrop-filter: blur(2px);
}

.panel {
  display: flex;
  flex-direction: column;
  width: min(560px, 100%);
  height: 100%;
  background: var(--paper);
  border-left: 1px solid var(--line);
  box-shadow: -20px 0 60px -30px rgb(36 31 24 / 50%);
  overflow: hidden;
}

.panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-3);
  padding: 22px 24px 14px;
  border-bottom: 1px solid var(--line);
}

.panel-head h2 {
  margin-top: 4px;
  font-size: clamp(22px, 2.6vw, 30px);
}

.close {
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--paper-2);
  color: var(--muted);
  font-size: 20px;
  line-height: 1;
}

.maturity {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 14px 24px;
  background: var(--paper-2);
  border-bottom: 1px solid var(--line);
}

.maturity-copy {
  display: grid;
  gap: 2px;
  font-size: 12px;
  color: var(--muted);
}

.maturity-copy b {
  color: var(--ink);
  font-size: 16px;
}

.maturity-sub {
  color: var(--faint);
  font-size: 11px;
}

.tabs {
  display: flex;
  gap: 4px;
  padding: 10px 20px 0;
  border-bottom: 1px solid var(--line);
}

.tabs button {
  padding: 8px 12px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 600;
}

.tabs button.on {
  border-bottom-color: var(--accent);
  color: var(--ink);
}

.body {
  flex: 1;
  overflow-y: auto;
  padding: 22px 24px;
}

.section {
  display: grid;
  gap: var(--space-4);
}

.idea {
  margin: 0;
  font-family: var(--serif);
  font-size: 20px;
  line-height: 1.35;
  color: var(--ink);
}

.anchor {
  display: grid;
  gap: 8px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper-2);
}

.anchor-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.snippet {
  margin: 0;
  padding: 12px;
  overflow-x: auto;
  border-radius: 8px;
  background: #22302c;
  color: #d8f3ea;
  font-family: var(--mono);
  font-size: 12px;
  line-height: 1.55;
}

.note {
  margin: 0;
  color: var(--muted);
  font-size: 12.5px;
}

.plain {
  margin: 0;
  padding: 14px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--muted);
  font-size: 13px;
}

.agent-note {
  display: grid;
  gap: 6px;
  padding: 12px 14px;
  border: 1px solid #b6dcd4;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  font-size: 13px;
}

.agent-note p {
  margin: 0;
}

.agent-note.fallback {
  border-color: #ebcfa3;
  background: var(--brush-soft);
  color: var(--brush);
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.agent-btn {
  justify-self: start;
}

.boundary {
  display: grid;
  gap: 8px;
  padding: 16px;
  border-radius: var(--radius-sm);
  background: var(--brush-soft);
  border: 1px solid #ebcfa3;
}

.boundary p:last-child {
  margin: 0;
  color: #6b3d09;
  font-size: 14px;
}

.hint {
  margin: 0;
  color: var(--muted);
  font-size: 12.5px;
}

.question {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.4;
}

.options {
  display: grid;
  gap: 8px;
}

.option {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 11px 13px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  text-align: left;
  font-size: 13px;
  transition: border-color 150ms ease-out, background 150ms ease-out;
}

.option:hover:not(:disabled) {
  border-color: var(--accent);
}

.option:disabled {
  cursor: default;
}

.option.correct {
  border-color: var(--done);
  background: var(--done-soft);
}

.option.wrong {
  border-color: var(--danger);
  background: #fbe4e2;
}

.letter {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  flex: 0 0 22px;
  border-radius: 50%;
  background: var(--paper-2);
  border: 1px solid var(--line);
  font-size: 11px;
  font-weight: 700;
}

.feedback {
  margin: 0;
  padding: 12px 14px;
  border-radius: var(--radius-sm);
  background: var(--paper-2);
  border: 1px solid var(--line);
  font-size: 13px;
  color: var(--muted);
}

.feedback b {
  color: var(--ink);
}

.panel-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: wrap;
  padding: 14px 20px;
  border-top: 1px solid var(--line);
  background: var(--paper-2);
}

.advance {
  display: flex;
  gap: 6px;
}

.skeleton {
  display: grid;
  gap: 10px;
}

.skeleton span {
  height: 14px;
  border-radius: 6px;
  background: linear-gradient(90deg, var(--paper-2), var(--bg-2), var(--paper-2));
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

.skeleton span:nth-child(2) {
  width: 86%;
}

.skeleton span:nth-child(3) {
  width: 64%;
}

.inline-error {
  display: grid;
  gap: 8px;
  padding: 14px;
  border: 1px solid #e7b6b2;
  border-radius: var(--radius-sm);
  background: #fbe4e2;
  color: #7f1d1d;
  font-size: 13px;
}

.inline-error.small {
  padding: 10px;
  font-size: 12px;
}

.inline-error p {
  margin: 0;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 180ms ease-out;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}
</style>
