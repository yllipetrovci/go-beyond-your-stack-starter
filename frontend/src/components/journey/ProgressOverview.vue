<script setup lang="ts">
import ProgressBar from '../ui/ProgressBar.vue'
import type { AnalysisSummary } from '../../types/analysis'

defineProps<{
  summary: AnalysisSummary
  doneCount: number
  totalCount: number
}>()
</script>

<template>
  <section class="card progress" aria-label="Your progress">
    <div class="head">
      <p class="eyebrow">Your progress</p>
      <b>{{ doneCount }} / {{ totalCount }}</b>
    </div>
    <ProgressBar :value="summary.progress_pct" thick label="Course progress" />
    <ul class="rows">
      <li><span><i class="sw done"></i>Mastered</span><b>{{ doneCount }}</b></li>
      <li><span><i class="sw brush"></i>Brush-up left</span><b>{{ summary.brushup }}</b></li>
      <li><span><i class="sw learn"></i>To learn</span><b>{{ summary.learn }}</b></li>
      <li><span><i class="sw time"></i>Time left</span><b>~{{ summary.remaining_minutes }}m</b></li>
    </ul>
    <p class="note">Mastery only moves when you pass a lesson check — watching isn't enough.</p>
  </section>
</template>

<style scoped>
.progress {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.head b {
  font-size: 15px;
}

.rows {
  display: grid;
  gap: 7px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.rows li {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
  color: var(--muted);
}

.rows li b {
  color: var(--ink);
}

.rows span {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

.sw {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--line-strong);
}

.sw.done {
  background: var(--done);
}

.sw.brush {
  background: var(--brush);
}

.sw.learn {
  background: var(--learn);
}

.sw.time {
  background: var(--accent);
}

.note {
  margin: 0;
  padding-top: var(--space-2);
  border-top: 1px solid var(--line);
  color: var(--faint);
  font-size: 11px;
  line-height: 1.5;
}
</style>
