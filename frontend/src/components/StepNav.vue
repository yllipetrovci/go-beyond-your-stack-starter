<script setup lang="ts">
import { RouterLink } from 'vue-router'

defineProps<{
  active: 'experience' | 'goal'
}>()
</script>

<template>
  <nav class="stepper" aria-label="Profile setup steps">
    <RouterLink
      to="/experience"
      class="step"
      :class="{ on: active === 'experience', done: active === 'goal' }"
    >
      <span class="num" aria-hidden="true">{{ active === 'goal' ? '✓' : '1' }}</span>
      <span class="step-copy">
        <b>Your experience</b>
        <em>technology + description</em>
      </span>
    </RouterLink>

    <span class="step-line" :class="{ done: active === 'goal' }" aria-hidden="true"></span>

    <RouterLink to="/goal" class="step" :class="{ on: active === 'goal' }">
      <span class="num" aria-hidden="true">2</span>
      <span class="step-copy">
        <b>Goal &amp; skills</b>
        <em>what you want, what you use</em>
      </span>
    </RouterLink>
  </nav>
</template>

<style scoped>
.stepper {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
}

.step {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px 6px 7px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--muted);
  text-align: left;
  text-decoration: none;
  transition: background 150ms ease-out, color 150ms ease-out;
}

.step:hover {
  background: var(--paper);
  color: var(--ink);
}

.step.on,
.step.done {
  color: var(--ink);
}

.step .num {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  flex: 0 0 26px;
  border-radius: 50%;
  background: var(--paper);
  border: 1.5px solid var(--line-strong);
  font-size: 11px;
  font-weight: 800;
  transition: background 150ms ease-out, border-color 150ms ease-out, color 150ms ease-out;
}

.step.on .num {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

.step.done .num {
  background: var(--done);
  border-color: var(--done);
  color: #FFFFFF;
}

.step.on .step-copy b {
  font-weight: 700;
}

.step-line {
  flex: 1;
  max-width: 96px;
  height: 2px;
  border-radius: 2px;
  background: var(--line);
  transition: background 150ms ease-out;
}

.step-line.done {
  background: var(--done);
}

.step-copy {
  display: grid;
  gap: 0;
}

.step-copy b {
  font-size: 12.5px;
}

.step-copy em {
  color: var(--faint);
  font-size: 10.5px;
  font-style: normal;
}

@media (max-width: 680px) {
  .stepper {
    flex-direction: column;
    align-items: flex-start;
    gap: 2px;
  }

  .step-line {
    display: none;
  }
}
</style>
