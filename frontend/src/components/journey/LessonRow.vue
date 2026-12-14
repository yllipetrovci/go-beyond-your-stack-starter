<script setup lang="ts">
import { computed } from 'vue'

import type { AnalysisConcept } from '../../types/analysis'
import { STATUS_LABEL } from '../../types/analysis'

const props = defineProps<{
  concept: AnalysisConcept
  index: number
  state: 'done' | 'current' | 'ready' | 'locked'
  lockedBy: string[]
}>()

const emit = defineEmits<{
  select: [concept: AnalysisConcept]
}>()

const action = computed(() => {
  if (props.state === 'done') return 'Review'
  if (props.state === 'current') return 'Continue'
  if (props.state === 'locked') return 'Locked'
  return 'Start'
})
</script>

<template>
  <li class="row-wrap" :class="state">
    <button
      class="row"
      :disabled="state === 'locked'"
      :aria-label="`${concept.title} — ${state === 'locked' ? `locked, finish ${lockedBy.join(', ')} first` : action}`"
      @click="emit('select', concept)"
    >
      <span class="num" :class="state" aria-hidden="true">
        <template v-if="state === 'done'">✓</template>
        <template v-else-if="state === 'locked'">🔒</template>
        <template v-else>{{ index + 1 }}</template>
      </span>

      <span class="body">
        <span class="title">{{ concept.title }}</span>
        <span class="meta">
          {{ concept.code }} · ~{{ concept.effort_minutes }} min
          <template v-if="concept.anchor_label"> · {{ concept.anchor_label }}</template>
          <template v-else> · new domain</template>
          <template v-if="state === 'locked' && lockedBy.length"> · needs {{ lockedBy.join(', ') }}</template>
        </span>
        <span v-if="state === 'current'" class="why">Next in your path — prerequisites complete.</span>
      </span>

      <span class="right">
        <span v-if="state === 'done'" class="tag done">Mastered</span>
        <span v-else-if="state === 'locked'" class="tag locked">Locked</span>
        <span v-else-if="concept.progress > 0" class="tag progress">In progress</span>
        <span v-else class="tag todo">{{ STATUS_LABEL[concept.status] }}</span>
        <span class="cta" aria-hidden="true">{{ action }} ›</span>
      </span>
    </button>
  </li>
</template>

<style scoped>
.row-wrap {
  list-style: none;
}

.row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: 11px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  text-align: left;
  transition: border-color 150ms ease-out, transform 150ms ease-out;
}

.row:hover:not(:disabled) {
  border-color: var(--accent);
  transform: translateY(-1px);
}

.row:disabled {
  cursor: not-allowed;
  opacity: 0.72;
  background: var(--paper-2);
}

.row-wrap.current .row {
  border-color: var(--accent);
  background: linear-gradient(120deg, var(--paper) 0%, var(--accent-soft) 220%);
}

.num {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  background: var(--paper-2);
  color: var(--muted);
  font-size: 12px;
  font-weight: 800;
}

.num.done {
  border-color: #BBF7D0;
  background: var(--done-soft);
  color: var(--done);
}

.num.current {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
}

.num.locked {
  border-style: dashed;
  font-size: 13px;
}

.body {
  display: grid;
  gap: 1px;
  flex: 1;
  min-width: 0;
}

.title {
  font-size: 13.5px;
  font-weight: 600;
  line-height: 1.25;
}

.meta {
  color: var(--faint);
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.why {
  color: var(--accent-ink);
  font-size: 11px;
}

.right {
  display: grid;
  justify-items: end;
  gap: 3px;
  flex: 0 0 auto;
}

.tag {
  padding: 2px 8px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--paper-2);
  color: var(--muted);
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
}

.tag.done {
  border-color: #BBF7D0;
  background: var(--done-soft);
  color: var(--done);
}

.tag.progress {
  border-color: #BFDBFE;
  background: var(--accent-soft);
  color: var(--accent-ink);
}

.tag.locked {
  color: var(--faint);
}

.cta {
  color: var(--accent-ink);
  font-size: 11.5px;
  font-weight: 700;
}

.row:disabled .cta {
  color: var(--faint);
}
</style>
