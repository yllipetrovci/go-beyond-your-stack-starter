<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { answerConceptCheck, ApiError, createConceptCheck } from '../../api/client'
import type { ConceptCheck, LessonCheckPass } from '../../types/analysis'
import ErrorNotice from '../ui/ErrorNotice.vue'
import LoadingBlock from '../ui/LoadingBlock.vue'

const props = defineProps<{
  analysisId: number
  conceptCode: string
}>()

const emit = defineEmits<{
  passed: [pass: LessonCheckPass]
}>()

const check = ref<ConceptCheck | null>(null)
const loading = ref(false)
const error = ref('')
const verifying = ref(false)
const wrong = ref<number[]>([])
const chosen = ref<number | null>(null)
const passed = ref(false)
const explanation = ref('')

const modeLabel = computed(() => {
  if (!check.value) return 'Lesson check'
  return check.value.mode === 'llm' ? 'Agent-written check' : 'Curated check'
})

watch(
  () => [props.analysisId, props.conceptCode],
  () => {
    if (!props.conceptCode) return
    void load()
  },
  { immediate: true },
)

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  check.value = null
  wrong.value = []
  chosen.value = null
  passed.value = false
  explanation.value = ''
  try {
    check.value = await createConceptCheck(props.analysisId, props.conceptCode)
  } catch (cause) {
    error.value = messageFor(cause)
  } finally {
    loading.value = false
  }
}

async function choose(index: number): Promise<void> {
  if (!check.value || passed.value || verifying.value || wrong.value.includes(index)) return

  verifying.value = true
  chosen.value = index
  error.value = ''
  try {
    const result = await answerConceptCheck(
      props.analysisId,
      props.conceptCode,
      check.value.id,
      index,
    )
    if (result.correct) {
      passed.value = true
      wrong.value = []
      chosen.value = index
      explanation.value = result.explanation
      emit('passed', { checkId: check.value.id, answerIndex: index })
    } else {
      wrong.value = [...wrong.value, index]
      chosen.value = null
    }
  } catch (cause) {
    error.value = messageFor(cause)
    chosen.value = null
  } finally {
    verifying.value = false
  }
}

function optionState(index: number): 'correct' | 'wrong' | 'chosen' | '' {
  if (passed.value && chosen.value === index) return 'correct'
  if (wrong.value.includes(index)) return 'wrong'
  if (chosen.value === index) return 'chosen'
  return ''
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}
</script>

<template>
  <section class="check">
    <LoadingBlock v-if="loading" :rows="3" />

    <ErrorNotice v-else-if="error" :message="error" @retry="load" />

    <template v-else-if="check">
      <div class="check-head">
        <p class="eyebrow">{{ modeLabel }}</p>
        <span class="rule">Answer correctly to unlock progress</span>
      </div>

      <p class="question">{{ check.question }}</p>

      <div class="options">
        <button
          v-for="(option, index) in check.options"
          :key="option"
          type="button"
          class="option"
          :class="optionState(index)"
          :disabled="passed || verifying || wrong.includes(index)"
          @click="choose(index)"
        >
          <span class="letter">{{ String.fromCharCode(65 + index) }}</span>
          <span>{{ option }}</span>
        </button>
      </div>

      <p v-if="passed" class="feedback correct" role="status">
        <b>Correct.</b> {{ explanation || 'Progress unlocked.' }}
      </p>
      <p v-else-if="wrong.length" class="feedback wrong" role="status">
        <b>Not quite.</b>
        That answer is not the one. Re-read the bridge and try another option.
      </p>
      <p v-else class="hint">
        Pick the answer that matches the idea — not the analogy. You can retry, but only a correct
        answer unlocks the next step.
      </p>
    </template>
  </section>
</template>

<style scoped>
.check {
  display: grid;
  gap: var(--space-3);
}

.check-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-2);
  flex-wrap: wrap;
}

.rule {
  color: var(--faint);
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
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

.option.chosen {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.option.correct {
  border-color: var(--done);
  background: var(--done-soft);
}

.option.wrong {
  border-color: var(--danger);
  background: #FEF2F2;
  opacity: 0.75;
}

.letter {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  flex: 0 0 22px;
  border-radius: 50%;
  border: 1px solid var(--line);
  background: var(--paper-2);
  font-size: 11px;
  font-weight: 700;
}

.feedback {
  margin: 0;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper-2);
  color: var(--muted);
  font-size: 13px;
}

.feedback b {
  color: var(--ink);
}

.feedback.correct {
  border-color: #BBF7D0;
  background: var(--done-soft);
}

.feedback.correct b {
  color: var(--done);
}

.feedback.wrong {
  border-color: #FECACA;
  background: #FEF2F2;
}

.feedback.wrong b {
  color: var(--danger);
}

.hint {
  margin: 0;
  color: var(--faint);
  font-size: 11.5px;
  line-height: 1.5;
}
</style>
