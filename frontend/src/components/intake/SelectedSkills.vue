<script setup lang="ts">
import SelectedSkillCard from '../SelectedSkillCard.vue'
import EmptyState from '../ui/EmptyState.vue'
import type { SelectedSkill } from '../../types/skill'

defineProps<{
  selected: SelectedSkill[]
}>()

const emit = defineEmits<{
  'set-level': [id: number, level: number]
  remove: [id: number]
  clear: []
}>()
</script>

<template>
  <section class="block">
    <div class="head">
      <p class="eyebrow">Selected · {{ selected.length }}</p>
      <button v-if="selected.length" class="text-btn" type="button" @click="emit('clear')">
        Clear
      </button>
    </div>

    <div v-if="selected.length" class="list">
      <SelectedSkillCard
        v-for="item in selected"
        :key="item.id"
        :skill="item"
        @set-level="(id, level) => emit('set-level', id, level)"
        @remove="(id) => emit('remove', id)"
      />
    </div>
    <EmptyState v-else message="No skills yet. Add a few — or start from zero below." />
  </section>
</template>

<style scoped>
.block {
  display: grid;
  gap: var(--space-3);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
}

.text-btn {
  border: 0;
  background: transparent;
  color: var(--accent);
  font-size: 12px;
  font-weight: 600;
}

.list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-2);
}

@media (max-width: 680px) {
  .list {
    grid-template-columns: 1fr;
  }
}
</style>
