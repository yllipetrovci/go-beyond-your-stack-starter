<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'

import { advanceConcept, ApiError, agentExplain, getBridge } from '../api/client'
import type { AgentBridge } from '../types/agent'
import type { Analysis, AnalysisConcept, LessonCheckPass } from '../types/analysis'
import { maturityLabel } from '../types/analysis'
import type { ConceptBridge } from '../types/concept'
import { trackTitle } from '../lib/lessons'
import LessonCheck from './journey/LessonCheck.vue'
import MaturityRing from './MaturityRing.vue'

const props = defineProps<{
  concept: AnalysisConcept | null
  analysisId: number
  stackId: string
  stackLabel: string
  learnerNotes: string
  open: boolean
  locked?: boolean
}>()

const emit = defineEmits<{
  close: []
  advanced: [payload: { analysis: Analysis; message: string }]
  ask: [concept: AnalysisConcept]
}>()

type Tab = 'bridge' | 'boundary' | 'check'

const tab = ref<Tab>('bridge')
const bridge = ref<ConceptBridge | null>(null)
const loading = ref(false)
const error = ref('')

const agent = ref<AgentBridge | null>(null)
const agentLoading = ref(false)
const agentError = ref('')

const pass = ref<LessonCheckPass | null>(null)
const advancing = ref(false)
const advanceError = ref('')
const checkRound = ref(0)

const progressPercent = computed(() =>
  props.concept ? Math.round(props.concept.progress * 100) : 0,
)
const canAdvance = computed(
  () => props.concept !== null && props.concept.current_maturity < props.concept.target_maturity,
)
const canMark = computed(() => canAdvance.value && !props.locked && pass.value !== null)

watch(
  () => props.concept?.code,
  (code) => {
    if (!code) return
    tab.value = 'bridge'
    pass.value = null
    advanceError.value = ''
    void loadBridge(code)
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

async function askAgent(): Promise<void> {
  if (!props.concept || agentLoading.value) return
  agentLoading.value = true
  agentError.value = ''
  try {
    agent.value = await agentExplain(props.concept.code, props.stackId, props.learnerNotes)
  } catch (cause) {
    agentError.value = messageFor(cause)
  } finally {
    agentLoading.value = false
  }
}

function onPassed(result: LessonCheckPass): void {
  pass.value = result
  advanceError.value = ''
}

async function advance(delta: number): Promise<void> {
  const concept = props.concept
  if (!concept || advancing.value) return
  if (delta > 0 && !canMark.value) return

  advancing.value = true
  advanceError.value = ''
  try {
    const updated = await advanceConcept(
      props.analysisId,
      concept.code,
      delta,
      delta > 0 ? (pass.value ?? undefined) : undefined,
    )
    const message =
      delta > 0
        ? `${concept.title} moved to ${maturityLabel(
            Math.min(concept.current_maturity + delta, concept.target_maturity),
          )}.`
        : `${concept.title} stepped back.`
    pass.value = null
    checkRound.value += 1
    emit('advanced', { analysis: updated, message })
  } catch (cause) {
    advanceError.value = messageFor(cause)
  } finally {
    advancing.value = false
  }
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
              <p class="eyebrow">{{ concept.code }} · {{ trackTitle(concept.track) }}</p>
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

          <nav class="steps" aria-label="Lesson steps">
            <button
              v-for="(item, i) in [
                { key: 'bridge', n: 1, label: 'Learn' },
                { key: 'boundary', n: 2, label: 'Boundary' },
                { key: 'check', n: 3, label: 'Check' },
              ] as const"
              :key="item.key"
              class="step"
              :class="{ on: tab === item.key, done: (item.key === 'bridge' && (tab === 'boundary' || tab === 'check')) || (item.key === 'boundary' && tab === 'check') || (item.key === 'check' && pass) }"
              :aria-current="tab === item.key ? 'step' : undefined"
              @click="tab = item.key"
            >
              <span class="snum" aria-hidden="true">{{ (item.key === 'check' && pass) ? '✓' : item.n }}</span>
              {{ item.label }}
            </button>
            <span class="steps-note" aria-hidden="true">pass the check to unlock progress</span>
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
              <section v-show="tab === 'bridge'" class="section">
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
                <button class="btn ghost agent-btn" @click="emit('ask', concept)">
                  ✦ Ask about this lesson
                </button>
              </section>

              <section v-show="tab === 'boundary'" class="section">
                <div class="boundary">
                  <p class="eyebrow">Where the analogy stops</p>
                  <p>{{ bridge.boundary }}</p>
                </div>
                <p class="hint">
                  The bridge gets you moving. The boundary is what you actually have to learn — knowing
                  it stops you from misusing Terraform later.
                </p>
              </section>

              <section v-show="tab === 'check'" class="section">
                <LessonCheck
                  :key="`${concept.code}-${checkRound}`"
                  :analysis-id="analysisId"
                  :concept-code="concept.code"
                  @passed="onPassed"
                />
              </section>
            </template>
          </div>

          <footer class="panel-foot">
            <ol class="mini-steps" aria-label="Progress through this lesson">
              <li :class="{ on: tab === 'bridge' }">Learn</li>
              <li :class="{ on: tab === 'boundary' }">Boundary</li>
              <li :class="{ on: tab === 'check', done: !!pass }">Check{{ pass ? ' ✓' : '' }}</li>
            </ol>
            <div class="gate">
              <p v-if="locked" class="gate-note">Locked — finish the prerequisite lessons first. You can read, but progress stays locked.</p>
              <p v-else-if="!canAdvance" class="gate-note">Mastered — review anything, or continue with the next lesson.</p>
              <p v-else-if="pass" class="gate-note ok">Check passed — continue to bank this lesson.</p>
              <p v-else-if="tab !== 'check'" class="gate-note">Step {{ tab === 'bridge' ? 1 : 2 }} of 3 — keep going, the check unlocks progress.</p>
              <p v-else class="gate-note">Step 3 of 3 — answer correctly to unlock progress.</p>
              <p v-if="advanceError" class="gate-error" role="alert">{{ advanceError }}</p>
            </div>

            <div class="actions">
              <button
                v-if="tab === 'bridge'"
                class="btn primary wide"
                @click="tab = 'boundary'"
              >
                Next: where it breaks →
              </button>
              <button
                v-else-if="tab === 'boundary'"
                class="btn primary wide"
                :disabled="locked"
                @click="tab = 'check'"
              >
                Start the check →
              </button>
              <template v-else>
                <button
                  class="btn ghost"
                  :disabled="!canMark || advancing"
                  title="Only after passing the check"
                  @click="advance(concept.target_maturity - concept.current_maturity)"
                >
                  I already know this
                </button>
                <div class="advance">
                  <button
                    class="btn ghost"
                    :disabled="advancing || concept.current_maturity <= concept.start_maturity"
                    aria-label="Step back one level"
                    @click="advance(-1)"
                  >
                    −
                  </button>
                  <button
                    class="btn primary"
                    :disabled="!canMark || advancing"
                    @click="advance(1)"
                  >
                    {{ advancing ? 'Saving…' : pass ? 'Complete lesson +1' : 'Pass the check first' }}
                  </button>
                </div>
              </template>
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
  height: 100dvh;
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

.steps {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 20px 0;
  border-bottom: 1px solid var(--line);
  flex-wrap: wrap;
}

.step {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 12px 9px;
  border: 0;
  border-bottom: 2px solid transparent;
  background: transparent;
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 700;
}

.step.on {
  border-bottom-color: var(--accent);
  color: var(--ink);
}

.snum {
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  background: var(--paper-2);
  font-size: 10.5px;
  font-weight: 800;
}

.step.on .snum {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
}

.step.done .snum {
  border-color: #BBF7D0;
  background: var(--done-soft);
  color: var(--done);
}

.steps-note {
  margin-left: auto;
  color: var(--faint);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.mini-steps {
  display: flex;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
  color: var(--faint);
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.mini-steps li {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--paper-2);
  border: 1px solid var(--line);
}

.mini-steps li.on {
  color: var(--accent-ink);
  border-color: #BFDBFE;
  background: var(--accent-soft);
}

.mini-steps li.done {
  color: var(--done);
  border-color: #BBF7D0;
  background: var(--done-soft);
}

.body {
  flex: 1;
  min-height: 0;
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
  background: #0F172A;
  color: #E2E8F0;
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
  border: 1px solid #BFDBFE;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  font-size: 13px;
}

.agent-note p {
  margin: 0;
}

.agent-note.fallback {
  border-color: #FDE68A;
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
  border: 1px solid #FDE68A;
}

.boundary p:last-child {
  margin: 0;
  color: #92400e;
  font-size: 14px;
}

.hint {
  margin: 0;
  color: var(--muted);
  font-size: 12.5px;
}

.panel-foot {
  display: grid;
  gap: 10px;
  padding: 14px 20px;
  border-top: 1px solid var(--line);
  background: var(--paper-2);
}

.gate {
  display: grid;
  gap: 4px;
}

.gate-note {
  margin: 0;
  color: var(--muted);
  font-size: 11.5px;
}

.gate-note.ok {
  color: var(--done);
  font-weight: 600;
}

.gate-error {
  margin: 0;
  color: var(--danger);
  font-size: 11.5px;
}

.actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  flex-wrap: wrap;
}

.advance {
  display: flex;
  gap: 6px;
}

@media (max-width: 560px) {
  .panel-foot {
    padding: 12px 16px;
  }

  .actions {
    display: grid;
    grid-template-columns: 1fr;
  }

  .actions > .btn {
    width: 100%;
  }

  .advance {
    display: grid;
    grid-template-columns: 48px minmax(0, 1fr);
    order: -1;
  }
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
  border: 1px solid #FECACA;
  border-radius: var(--radius-sm);
  background: #FEF2F2;
  color: #991B1B;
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
