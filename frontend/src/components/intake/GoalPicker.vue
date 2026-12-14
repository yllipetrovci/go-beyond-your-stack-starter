<script setup lang="ts">
import OptionCard from '../ui/OptionCard.vue'
import type { Goal, GoalId } from '../../types/profile'

defineProps<{
  goals: readonly Goal[]
  modelValue: GoalId
  customGoal: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: GoalId]
  'update:customGoal': [value: string]
}>()

function onCustomInput(event: Event): void {
  emit('update:customGoal', (event.target as HTMLInputElement).value)
}
</script>

<template>
  <div class="wrap">
    <div class="grid">
      <OptionCard
        v-for="option in goals"
        :key="option.id"
        :title="option.title"
        :detail="option.detail"
        :selected="modelValue === option.id"
        @click="emit('update:modelValue', option.id)"
      />
    </div>

    <label v-if="modelValue === 'custom'" class="field">
      <span>Your goal</span>
      <input
        :value="customGoal"
        maxlength="120"
        placeholder="e.g. ship a Terraform module for my team"
        @input="onCustomInput"
      />
    </label>
  </div>
</template>

<style scoped>
.wrap {
  display: grid;
  gap: var(--space-3);
}

.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-2);
}

.field {
  display: grid;
  gap: 6px;
  color: var(--muted);
  font-size: 12px;
}

input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  color: var(--ink);
  font-size: 13px;
}

input::placeholder {
  color: var(--faint);
}

@media (max-width: 680px) {
  .grid {
    grid-template-columns: 1fr;
  }
}
</style>
