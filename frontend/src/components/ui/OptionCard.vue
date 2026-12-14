<script setup lang="ts">
defineProps<{
  title: string
  detail?: string
  badge?: string
  selected?: boolean
}>()
</script>

<template>
  <button type="button" class="option" :class="{ selected, 'with-badge': badge }" :aria-pressed="selected">
    <span v-if="badge" class="badge">{{ badge }}</span>
    <strong>{{ title }}</strong>
    <span v-if="detail" class="detail">{{ detail }}</span>
  </button>
</template>

<style scoped>
.option {
  display: grid;
  gap: 3px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  text-align: left;
  transition: border-color 150ms ease-out, background 150ms ease-out;
}

.option:hover {
  border-color: var(--line-strong);
}

.option.selected {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.with-badge {
  gap: 3px;
  padding: 14px;
  border-radius: var(--radius-md);
  box-shadow: var(--shadow);
  transition: border-color 150ms ease-out, transform 150ms ease-out;
}

.with-badge:hover {
  transform: translateY(-2px);
}

.with-badge.selected {
  background: var(--paper);
  box-shadow: inset 0 0 0 1px var(--accent), var(--shadow);
}

.badge {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  margin-bottom: 4px;
  border-radius: 9px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 11px;
  font-weight: 800;
}

strong {
  font-size: 13px;
  line-height: 1.25;
}

.with-badge strong {
  line-height: 1.2;
}

.detail {
  color: var(--muted);
  font-size: 11.5px;
  line-height: 1.35;
}

.with-badge .detail {
  font-size: 11px;
  line-height: 1.3;
}
</style>
