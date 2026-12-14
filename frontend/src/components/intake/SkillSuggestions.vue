<script setup lang="ts">
import type { Skill } from '../../types/skill'

defineProps<{
  skills: Skill[]
}>()

const emit = defineEmits<{
  add: [skill: Skill]
}>()
</script>

<template>
  <div class="suggested">
    <span class="label">Start with:</span>
    <button v-for="skill in skills" :key="skill.id" class="chip" type="button" @click="emit('add', skill)">
      + {{ skill.name }}
    </button>
  </div>
</template>

<style scoped>
.suggested {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.label {
  color: var(--faint);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.chip {
  padding: 4px 10px;
  border: 1px solid #BFDBFE;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 11.5px;
  font-weight: 600;
}

.chip:hover {
  background: #DBEAFE;
}
</style>
