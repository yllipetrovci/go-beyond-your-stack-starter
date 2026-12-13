<script setup lang="ts">
import { computed, ref } from 'vue'

import { buildParentIndex, filterSkills, groupSkills, parentName } from '../lib/skills'
import type { Skill } from '../types/skill'

const props = defineProps<{
  skills: Skill[]
  selectedIds: number[]
  loading: boolean
  error: string
}>()

const emit = defineEmits<{
  add: [skill: Skill]
  retry: []
}>()

const query = ref('')
const expanded = ref<Set<number>>(new Set())

const groups = computed(() => groupSkills(props.skills))
const results = computed(() => filterSkills(props.skills, query.value))
const parentIndex = computed(() => buildParentIndex(props.skills))

function toggle(id: number): void {
  const next = new Set(expanded.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  expanded.value = next
}

function isSelected(id: number): boolean {
  return props.selectedIds.includes(id)
}
</script>

<template>
  <div class="browser">
    <label class="search">
      <span aria-hidden="true">⌕</span>
      <input
        v-model="query"
        type="search"
        placeholder="Search 100 skills — try Docker, SQL, Git"
        :disabled="loading"
        aria-label="Search skills"
      />
    </label>

    <div v-if="loading" class="skeleton" aria-label="Loading skills">
      <span v-for="n in 6" :key="n" class="skeleton-row"></span>
    </div>

    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <button class="retry" @click="emit('retry')">Retry</button>
    </div>

    <p v-else-if="query.trim() && results.length === 0" class="empty">
      No skills match “{{ query }}”.
    </p>

    <ul v-else-if="query.trim()" class="list search-results">
      <li v-for="skill in results" :key="skill.id" class="row">
        <span class="name">{{ skill.name }}</span>
        <span class="parent">{{ parentName(skill, parentIndex) }}</span>
        <button
          class="add"
          :disabled="isSelected(skill.id)"
          :aria-label="`Add ${skill.name}`"
          @click="emit('add', skill)"
        >
          {{ isSelected(skill.id) ? '✓' : '+' }}
        </button>
      </li>
    </ul>

    <ul v-else class="list">
      <li v-for="group in groups" :key="group.root.id" class="group">
        <div class="row root">
          <button
            v-if="group.children.length"
            class="expand"
            :class="{ open: expanded.has(group.root.id) }"
            :aria-expanded="expanded.has(group.root.id)"
            :aria-label="`${expanded.has(group.root.id) ? 'Collapse' : 'Expand'} ${group.root.name}`"
            @click="toggle(group.root.id)"
          >
            ▸
          </button>
          <span v-else class="expand spacer"></span>
          <span class="name">{{ group.root.name }}</span>
          <span v-if="group.children.length" class="count">{{ group.children.length }}</span>
          <button
            class="add"
            :disabled="isSelected(group.root.id)"
            :aria-label="`Add ${group.root.name}`"
            @click="emit('add', group.root)"
          >
            {{ isSelected(group.root.id) ? '✓' : '+' }}
          </button>
        </div>

        <ul v-if="expanded.has(group.root.id)" class="children">
          <li v-for="child in group.children" :key="child.id" class="row child">
            <span class="name">{{ child.name }}</span>
            <button
              class="add"
              :disabled="isSelected(child.id)"
              :aria-label="`Add ${child.name}`"
              @click="emit('add', child)"
            >
              {{ isSelected(child.id) ? '✓' : '+' }}
            </button>
          </li>
        </ul>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.browser {
  display: grid;
  gap: 8px;
}

.search {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  color: var(--muted);
}

.search input {
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 13px;
}

.search input::placeholder {
  color: var(--faint);
}

.list {
  max-height: 300px;
  margin: 0;
  padding: 0;
  overflow: auto;
  list-style: none;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
}

.row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-bottom: 1px solid var(--line);
  font-size: 13px;
}

.row:last-child {
  border-bottom: 0;
}

.row.root {
  background: var(--paper-2);
  font-weight: 600;
}

.name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.parent {
  margin-left: auto;
  color: var(--faint);
  font-size: 11px;
}

.count {
  margin-left: auto;
  min-width: 20px;
  padding: 1px 6px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--faint);
  font-size: 10px;
  text-align: center;
}

.add {
  width: 24px;
  height: 24px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--paper);
  color: var(--accent);
  font-size: 14px;
  font-weight: 700;
  line-height: 1;
  transition: border-color 120ms ease-out, background 120ms ease-out;
}

.add:hover:not(:disabled) {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.add:disabled {
  color: var(--done);
  border-color: #b9dfc4;
  background: var(--done-soft);
  cursor: default;
}

.expand {
  width: 18px;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 12px;
  transition: transform 150ms ease-out;
}

.expand.open {
  transform: rotate(90deg);
}

.spacer {
  width: 18px;
}

.children {
  margin: 0;
  padding: 0;
  list-style: none;
  background: var(--bg-2);
}

.row.child {
  padding-left: 36px;
}

.skeleton {
  display: grid;
  gap: 6px;
  padding: 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.skeleton-row {
  height: 18px;
  border-radius: 5px;
  background: linear-gradient(90deg, var(--paper-2), var(--bg-2), var(--paper-2));
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

.error {
  padding: 12px;
  border: 1px solid #e7b6b2;
  border-radius: var(--radius-sm);
  background: #fbe4e2;
  color: #7f1d1d;
  font-size: 12px;
}

.error p {
  margin: 0 0 8px;
}

.retry {
  padding: 5px 10px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--paper);
  font-size: 12px;
}

.empty {
  margin: 0;
  padding: 18px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--muted);
  font-size: 12px;
  text-align: center;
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
