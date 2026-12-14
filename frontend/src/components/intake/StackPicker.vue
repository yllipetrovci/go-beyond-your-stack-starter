<script setup lang="ts">
import OptionCard from '../ui/OptionCard.vue'
import type { Stack } from '../../types/concept'

defineProps<{
  stacks: readonly Stack[]
  modelValue: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<template>
  <div class="grid">
    <OptionCard
      v-for="option in stacks"
      :key="option.id"
      :badge="option.short"
      :title="option.label"
      :detail="option.tagline"
      :selected="modelValue === option.id"
      @click="emit('update:modelValue', option.id)"
    />
  </div>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: var(--space-2);
}

@media (max-width: 1080px) {
  .grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 680px) {
  .grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
