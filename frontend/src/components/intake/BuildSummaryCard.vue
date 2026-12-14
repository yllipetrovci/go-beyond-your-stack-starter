<script setup lang="ts">
import type { SelectedSkill } from '../../types/skill'

defineProps<{
  stackLabel: string
  tagline: string
  selectedCount: number
  strongest: SelectedSkill | null
}>()
</script>

<template>
  <section class="card summary">
    <p class="eyebrow">Your bridge</p>
    <p class="title">{{ stackLabel }}</p>
    <p class="muted small">{{ tagline }}</p>
    <hr />
    <p class="big">{{ selectedCount }} {{ selectedCount === 1 ? 'skill' : 'skills' }}</p>
    <p v-if="strongest" class="muted small">
      Strongest: {{ strongest.name }} · {{ strongest.level }}/5
    </p>
    <p v-else class="muted small">Add at least one skill, or start from zero.</p>

    <ul class="checklist">
      <li><span>✓</span> Sets your starting maturity per concept</li>
      <li><span>✓</span> Shows the exact climb on a journey line</li>
      <li><span>✓</span> Explains the idea in your own vocabulary</li>
    </ul>
  </section>
</template>

<style scoped>
.summary {
  display: grid;
  gap: 5px;
  padding: var(--space-4);
}

.title {
  margin: 2px 0 0;
  font-family: var(--serif);
  font-size: 20px;
}

.small {
  font-size: 11.5px;
}

.big {
  margin: 2px 0 0;
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.checklist {
  display: grid;
  gap: 7px;
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  color: var(--muted);
  font-size: 12px;
}

.checklist span {
  margin-right: 5px;
  color: var(--done);
  font-weight: 700;
}
</style>
