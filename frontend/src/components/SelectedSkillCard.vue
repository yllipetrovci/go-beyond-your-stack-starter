<script setup lang="ts">
import { LEVELS, LEVEL_LABELS, type SelectedSkill } from '../types/skill'

const props = defineProps<{
  skill: SelectedSkill
}>()

const emit = defineEmits<{
  setLevel: [id: number, level: number]
  remove: [id: number]
}>()
</script>

<template>
  <article class="skill">
    <div class="head">
      <span class="name">{{ skill.name }}</span>
      <button class="remove" :aria-label="`Remove ${skill.name}`" @click="emit('remove', skill.id)">
        ×
      </button>
    </div>

    <div class="levels" role="group" :aria-label="`Level for ${skill.name}`">
      <button
        v-for="level in LEVELS"
        :key="level"
        :class="{ on: skill.level === level }"
        :aria-pressed="skill.level === level"
        @click="emit('setLevel', skill.id, level)"
      >
        {{ level }}
      </button>
    </div>

    <p class="caption">{{ skill.level }} · {{ LEVEL_LABELS[props.skill.level] }}</p>
  </article>
</template>

<style scoped>
.skill {
  padding: 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper-2);
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.name {
  overflow: hidden;
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.remove {
  border: 0;
  background: transparent;
  color: var(--faint);
  font-size: 16px;
  line-height: 1;
}

.remove:hover {
  color: var(--danger);
}

.levels {
  display: flex;
  gap: 4px;
  margin: 8px 0 5px;
}

.levels button {
  width: 30px;
  height: 24px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--paper);
  color: var(--muted);
  font-size: 11px;
  transition: border-color 120ms ease-out, background 120ms ease-out;
}

.levels button:hover {
  border-color: var(--accent);
}

.levels button.on {
  border-color: var(--accent);
  background: var(--accent);
  color: #FFFFFF;
  font-weight: 700;
}

.caption {
  margin: 0;
  color: var(--muted);
  font-size: 11px;
}
</style>
