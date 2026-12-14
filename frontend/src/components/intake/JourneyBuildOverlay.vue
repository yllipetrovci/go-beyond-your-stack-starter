<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    stackLabel: string
    goalTitle: string
    skillCount: number
    strongestName?: string | null
    /** Real backend stage, when known: profile first, then analysis. */
    phase?: 'idle' | 'profile' | 'analysis'
  }>(),
  { strongestName: null, phase: 'profile' },
)

const steps = computed(() => [
  {
    title: `Reading your ${props.stackLabel} background`,
    detail: 'Your experience becomes the starting point — not a blank slate.',
  },
  {
    title: `Matching ${props.skillCount} ${props.skillCount === 1 ? 'skill' : 'skills'} to Terraform`,
    detail: props.strongestName
      ? `Your strongest signal: ${props.strongestName}. Similar ideas transfer first.`
      : 'Similar ideas transfer first; new ground is flagged honestly.',
  },
  {
    title: 'Scoring your starting maturity',
    detail: 'Every concept gets a 0–5 start and a personal target.',
  },
  {
    title: `Building your ${props.goalTitle} path`,
    detail: 'Ordering lessons, locking prerequisites, writing every check.',
  },
])

const tips = computed(() => [
  `Your ${props.stackLabel} habits map to real Terraform ideas — init, plan and apply.`,
  'A lesson only counts after you pass its check. Watching is never enough.',
  'Locked lessons show exactly which prerequisite unlocks them.',
])

const tick = ref(0)
let timer: number | undefined

onMounted(() => {
  timer = window.setInterval(() => {
    tick.value += 1
  }, 1100)
})

onUnmounted(() => {
  if (timer !== undefined) window.clearInterval(timer)
})

// Auto-advance one step roughly every 1.1s; the real backend stage can only
// push us forward faster, never backward.
const autoStep = computed(() => Math.min(steps.value.length - 1, Math.floor(tick.value / 1)))
const phaseStep = computed(() => (props.phase === 'analysis' ? 2 : 0))
const activeStep = computed(() => Math.max(autoStep.value, phaseStep.value))
const tip = computed(() => tips.value[Math.floor(tick.value / 2) % tips.value.length])
const progress = computed(() => Math.min(92, 12 + activeStep.value * 24 + (tick.value % 2) * 4))
</script>

<template>
  <div class="overlay" role="status" aria-live="polite" aria-label="Building your journey">
    <div class="card">
      <div class="orb" aria-hidden="true"><span></span></div>
      <p class="eyebrow">Building your journey</p>
      <h2>Generating your personal Terraform path…</h2>
      <p class="lede">
        Matching your {{ stackLabel }} experience to every concept, so you never start from zero.
      </p>

      <div class="bar" aria-hidden="true"><span :style="{ width: `${progress}%` }"></span></div>

      <ol class="steps">
        <li
          v-for="(step, i) in steps"
          :key="step.title"
          :class="{ done: i < activeStep, on: i === activeStep }"
        >
          <span class="mark" aria-hidden="true">
            <template v-if="i < activeStep">✓</template>
            <template v-else-if="i === activeStep"><span class="pulse"></span></template>
            <template v-else>{{ i + 1 }}</template>
          </span>
          <span class="copy">
            <b>{{ step.title }}</b>
            <small>{{ step.detail }}</small>
          </span>
        </li>
      </ol>

      <p class="tip" aria-hidden="true">✦ {{ tip }}</p>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgb(15 23 42 / 48%);
  backdrop-filter: blur(6px);
  animation: fade 200ms ease-out;
}

.card {
  display: grid;
  gap: 8px;
  width: min(520px, 100%);
  padding: 28px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--paper);
  box-shadow: 0 24px 70px -24px rgb(15 23 42 / 45%);
  text-align: left;
}

.orb {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  margin-bottom: 4px;
  border-radius: 50%;
  background: var(--accent-soft);
}

.orb span {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 3px solid var(--line-strong);
  border-top-color: var(--accent);
  animation: spin 900ms linear infinite;
}

h2 {
  margin: 0;
  font-size: 21px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.lede {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}

.bar {
  height: 8px;
  margin: 8px 0 4px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--bg-2);
}

.bar span {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), #38bdf8);
  transition: width 600ms ease-out;
}

.steps {
  display: grid;
  gap: 6px;
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
}

.steps li {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 9px 10px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--faint);
}

.steps li.on {
  border-color: #bfdbfe;
  background: var(--accent-soft);
  color: var(--ink);
}

.steps li.done {
  color: var(--muted);
}

.mark {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  background: var(--paper-2);
  font-size: 11px;
  font-weight: 800;
}

li.on .mark {
  border-color: var(--accent);
  background: var(--accent);
  color: #fff;
}

li.done .mark {
  border-color: #bbf7d0;
  background: var(--done-soft);
  color: var(--done);
}

.copy {
  display: grid;
  gap: 0;
}

.copy b {
  font-size: 13px;
}

.copy small {
  font-size: 11.5px;
}

.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #fff;
  animation: pulse 1.1s ease-in-out infinite;
}

.tip {
  margin: 8px 0 0;
  padding-top: 10px;
  border-top: 1px solid var(--line);
  color: var(--accent-ink);
  font-size: 12px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.45;
    transform: scale(0.8);
  }
}

@keyframes fade {
  from {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .orb span,
  .pulse {
    animation: none;
  }
}
</style>
