<script setup lang="ts">
import { RouterLink } from 'vue-router'

import MaturityRing from '../MaturityRing.vue'
import ProgressBar from '../ui/ProgressBar.vue'

defineProps<{
  goalTitle: string
  stackLabel: string
  doneCount: number
  totalCount: number
  remainingMinutes: number
  progressPct: number
  nextTitle: string | null
}>()

const emit = defineEmits<{
  continue: []
}>()
</script>

<template>
  <section class="card course-head">
    <div class="main">
      <nav class="crumbs" aria-label="Breadcrumb">
        <RouterLink to="/experience">Home</RouterLink>
        <span aria-hidden="true">/</span>
        <span class="here">Terraform path</span>
      </nav>
      <p class="eyebrow">Your course · {{ goalTitle }}</p>
      <h1 class="display">Learn Terraform through {{ stackLabel }}.</h1>
      <p class="lede">
        {{ doneCount }} of {{ totalCount }} lessons mastered
        <span aria-hidden="true">·</span> ~{{ remainingMinutes }} min left
        <template v-if="nextTitle"> <span aria-hidden="true">·</span> next: {{ nextTitle }}</template>
      </p>
      <div class="bar-row">
        <ProgressBar :value="progressPct" thick :label="`Course progress ${Math.round(progressPct)} percent`" />
        <span class="pct pill accent">{{ Math.round(progressPct) }}%</span>
      </div>
    </div>

    <div class="side">
      <MaturityRing :value="progressPct / 100" :size="84" :stroke="8" tone="accent" />
      <button v-if="nextTitle" class="btn primary big" @click="emit('continue')">
        Continue → <span class="sub">{{ nextTitle }}</span>
      </button>
      <p v-else class="done-note">Every lesson mastered. Review below or start a new goal.</p>
      <RouterLink class="switch" to="/experience">{{ stackLabel }} · change background</RouterLink>
    </div>
  </section>
</template>

<style scoped>
.course-head {
  display: flex;
  gap: var(--space-5);
  padding: var(--space-5);
  align-items: stretch;
  background:
    radial-gradient(circle at 100% 0%, var(--accent-soft) 0%, transparent 55%),
    var(--paper);
}

.main {
  display: grid;
  gap: 6px;
  flex: 1.6;
  min-width: 0;
  align-content: start;
}

.crumbs {
  display: flex;
  gap: 6px;
  font-size: 11.5px;
  color: var(--faint);
}

.crumbs a {
  color: var(--faint);
  text-decoration: none;
}

.crumbs a:hover {
  color: var(--accent-ink);
}

.here {
  color: var(--muted);
  font-weight: 600;
}

.course-head h1 {
  font-size: clamp(28px, 4vw, 42px);
}

.lede {
  margin: 2px 0 8px;
  color: var(--muted);
  font-size: 13.5px;
}

.bar-row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.bar-row :deep(.bar) {
  flex: 1;
}

.pct {
  flex: 0 0 auto;
}

.side {
  display: grid;
  gap: var(--space-3);
  flex: 0 0 280px;
  justify-items: center;
  align-content: start;
  padding: var(--space-3);
  border-left: 1px solid var(--line);
}

.big {
  width: 100%;
  flex-direction: column;
  gap: 1px;
  padding: 12px 14px;
  line-height: 1.2;
}

.big .sub {
  max-width: 100%;
  overflow: hidden;
  font-size: 11px;
  font-weight: 500;
  opacity: 0.85;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.switch {
  color: var(--faint);
  font-size: 11.5px;
  text-decoration: none;
}

.switch:hover {
  color: var(--accent-ink);
}

.done-note {
  margin: 0;
  color: var(--done);
  font-size: 13px;
  font-weight: 600;
  text-align: center;
}

@media (max-width: 900px) {
  .course-head {
    flex-direction: column;
  }

  .side {
    border-left: 0;
    border-top: 1px solid var(--line);
    justify-items: start;
  }

  .big {
    max-width: 420px;
  }
}
</style>
