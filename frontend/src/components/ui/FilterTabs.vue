<script setup lang="ts">
defineProps<{
  modelValue: string
  options: readonly { key: string; label: string; count?: number }[]
  label?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <div class="tabs" role="group" :aria-label="label ?? 'Filter'">
    <button
      v-for="option in options"
      :key="option.key"
      type="button"
      :class="{ on: modelValue === option.key }"
      :aria-pressed="modelValue === option.key"
      @click="emit('update:modelValue', option.key)"
    >
      {{ option.label }}
      <span v-if="option.count !== undefined" class="count">{{ option.count }}</span>
    </button>
  </div>
</template>

<style scoped>
.tabs {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--paper);
}

button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 13px;
  border: 0;
  border-right: 1px solid var(--line);
  background: transparent;
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 600;
}

button:last-child {
  border-right: 0;
}

button.on {
  background: var(--accent-soft);
  color: var(--accent-ink);
}

.count {
  color: var(--faint);
  font-size: 10px;
  font-weight: 700;
}

button.on .count {
  color: var(--accent-ink);
}
</style>
