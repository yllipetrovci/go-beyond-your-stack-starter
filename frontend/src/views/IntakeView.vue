<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import SelectedSkillCard from '../components/SelectedSkillCard.vue'
import SkillBrowser from '../components/SkillBrowser.vue'
import { ApiError, createAnalysis, createProfile } from '../api/client'
import { useSkills } from '../composables/useSkills'
import { describeExperience } from '../lib/experience'
import { GOALS } from '../lib/goals'
import { isStackId, STACKS, stackById } from '../lib/stacks'
import { loadJson, saveJson } from '../lib/storage'
import type { Goal, GoalId, ProfilePayload } from '../types/profile'
import type { SelectedSkill, Skill, SkillLevel } from '../types/skill'

const emit = defineEmits<{
  analyzed: [result: { analysisId: number; request: ProfilePayload }]
}>()

const DRAFT_KEY = 'bridgeform.profile.v2'

const EXPERIENCE_HINTS: Record<string, string> = {
  typescript: 'e.g. I build React dashboards with hooks, TypeScript and a design system.',
  python: 'e.g. I build Django APIs, model data and ship migrations.',
  java: 'e.g. I build Spring Boot services with JPA, Maven and Docker.',
  csharp: 'e.g. I build .NET APIs with EF Core, DI and NuGet.',
  docker: 'e.g. I run Docker Compose stacks and deploy to Kubernetes with kubectl.',
}

interface ProfileDraft {
  stackId: string
  goalId: GoalId
  customGoal: string
  notes: string
  fromZero: boolean
  skills: SelectedSkill[]
}

const EMPTY_DRAFT: ProfileDraft = {
  stackId: 'typescript',
  goalId: 'aws-foundations',
  customGoal: '',
  notes: '',
  fromZero: false,
  skills: [],
}

const draft = loadDraft()
const step = ref<1 | 2>(1)
const stackId = ref(draft.stackId)
const goalId = ref<GoalId>(draft.goalId)
const customGoal = ref(draft.customGoal)
const notes = ref(draft.notes)
const fromZero = ref(draft.fromZero)
const selected = ref<SelectedSkill[]>(draft.skills)
const submitting = ref(false)
const submitError = ref('')

const { skills, status, error, load } = useSkills()

const stack = computed(() => stackById(stackId.value))
const profileSummary = computed(() =>
  describeExperience(stackId.value, notes.value, selected.value),
)
const experiencePlaceholder = computed(
  () =>
    EXPERIENCE_HINTS[stackId.value] ??
    'e.g. what have you built, and what tools did you use?',
)
const selectedIds = computed(() => selected.value.map((item) => item.id))
const strongest = computed(() =>
  selected.value.reduce<SelectedSkill | null>(
    (best, item) => (best === null || item.level > best.level ? item : best),
    null,
  ),
)
const goal = computed<Goal>(() => GOALS.find((item) => item.id === goalId.value) ?? GOALS[0]!)
const goalPayload = computed<Goal>(() =>
  goalId.value === 'custom'
    ? { id: 'custom', title: customGoal.value.trim() || 'Custom goal', detail: 'Your own goal' }
    : goal.value,
)
const canAnalyze = computed(() => fromZero.value || selected.value.length > 0)
const customGoalMissing = computed(() => goalId.value === 'custom' && !customGoal.value.trim())
const canSubmit = computed(() => canAnalyze.value && !customGoalMissing.value)
const suggested = computed(() =>
  stack.value.skills
    .map((id) => skills.value.find((skill) => skill.id === id))
    .filter((skill): skill is Skill => skill !== undefined && !selectedIds.value.includes(skill.id)),
)

watch(
  [stackId, goalId, customGoal, notes, fromZero, selected],
  () => {
    saveJson(DRAFT_KEY, {
      stackId: stackId.value,
      goalId: goalId.value,
      customGoal: customGoal.value,
      notes: notes.value,
      fromZero: fromZero.value,
      skills: selected.value,
    } satisfies ProfileDraft)
  },
  { deep: true },
)

function goTo(next: 1 | 2): void {
  step.value = next
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function addSkill(skill: Skill): void {
  if (selected.value.some((item) => item.id === skill.id)) return
  selected.value = [...selected.value, { id: skill.id, name: skill.name, level: 3 }]
}

function removeSkill(id: number): void {
  selected.value = selected.value.filter((item) => item.id !== id)
}

function setLevel(id: number, level: number): void {
  const next = clampLevel(level)
  selected.value = selected.value.map((item) => (item.id === id ? { ...item, level: next } : item))
}

function clearSkills(): void {
  selected.value = []
}

async function submit(): Promise<void> {
  if (!canSubmit.value || submitting.value) return

  const request: ProfilePayload = {
    goal: goalPayload.value,
    customGoal: customGoal.value.trim(),
    stackId: stackId.value,
    skills: selected.value,
    notes: notes.value.trim(),
    fromZero: fromZero.value,
  }

  submitting.value = true
  submitError.value = ''

  try {
    const profile = await createProfile(request)
    const analysis = await createAnalysis(profile.id, stackId.value)
    emit('analyzed', { analysisId: analysis.id, request })
  } catch (cause) {
    submitError.value = messageFor(cause)
  } finally {
    submitting.value = false
  }
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return 'Could not reach the API. Is the backend running?'
}

function clampLevel(value: number): SkillLevel {
  if (value <= 1) return 1
  if (value >= 5) return 5
  return value as SkillLevel
}

function loadDraft(): ProfileDraft {
  const raw = loadJson<Partial<ProfileDraft>>(DRAFT_KEY, {})
  return {
    stackId: isStackId(raw.stackId) ? raw.stackId : EMPTY_DRAFT.stackId,
    goalId: isGoalId(raw.goalId) ? raw.goalId : EMPTY_DRAFT.goalId,
    customGoal: typeof raw.customGoal === 'string' ? raw.customGoal.slice(0, 500) : '',
    notes: typeof raw.notes === 'string' ? raw.notes.slice(0, 500) : '',
    fromZero: raw.fromZero === true,
    skills: Array.isArray(raw.skills) ? raw.skills.filter(isSelectedSkill) : [],
  }
}

function isGoalId(value: unknown): value is GoalId {
  return GOALS.some((item) => item.id === value)
}

function isSelectedSkill(value: unknown): value is SelectedSkill {
  if (!value || typeof value !== 'object') return false
  const item = value as Partial<SelectedSkill>
  return typeof item.id === 'number' && typeof item.name === 'string' && isLevel(item.level)
}

function isLevel(value: unknown): value is SkillLevel {
  return value === 1 || value === 2 || value === 3 || value === 4 || value === 5
}
</script>

<template>
  <section class="view">
    <header class="hero">
      <p class="eyebrow">Terraform, in your language</p>
      <h1 class="display">
        {{ step === 1 ? 'First — what do you already know?' : 'Where do you want to go?' }}
      </h1>
      <p class="lede">
        <template v-if="step === 1">
          Pick the technology you know best and describe your experience. We write it down as your
          starting profile, then every Terraform concept starts from what actually transfers.
        </template>
        <template v-else>
          Now choose your goal and the skills you use. We turn that experience into a measurable
          journey instead of a beginner course.
        </template>
      </p>
    </header>

    <ol class="steps" aria-label="Intake steps">
      <li :class="{ on: step === 1, done: step > 1 }">
        <span class="num">1</span>
        <span class="step-copy">
          <b>Your experience</b>
          <em>technology + description</em>
        </span>
      </li>
      <li :class="{ on: step === 2 }">
        <span class="num">2</span>
        <span class="step-copy">
          <b>Goal &amp; skills</b>
          <em>what you want, what you use</em>
        </span>
      </li>
    </ol>

    <div v-if="step === 1" class="layout">
      <div class="stack">
        <section class="block">
          <div class="block-head">
            <p class="eyebrow">1 · Which technology do you know best?</p>
            <span class="hint">pick one — it anchors every analogy</span>
          </div>
          <div class="stacks">
            <button
              v-for="option in STACKS"
              :key="option.id"
              class="stack-card"
              :class="{ selected: stackId === option.id }"
              :aria-pressed="stackId === option.id"
              @click="stackId = option.id"
            >
              <span class="stack-short">{{ option.short }}</span>
              <strong>{{ option.label }}</strong>
              <span>{{ option.tagline }}</span>
            </button>
          </div>
        </section>

        <section class="block">
          <div class="block-head">
            <p class="eyebrow">2 · Describe your experience</p>
            <span class="hint">{{ notes.length }} / 500</span>
          </div>
          <label class="field">
            <textarea
              v-model="notes"
              maxlength="500"
              rows="5"
              :placeholder="experiencePlaceholder"
            ></textarea>
            <span class="hint">
              A sentence or two is enough. It is saved with your profile and used by the agent.
            </span>
          </label>
        </section>
      </div>

      <aside class="rail">
        <section class="summary-card">
          <p class="eyebrow">Your experience, written down</p>
          <p class="summary-title">{{ stack.label }}</p>
          <p class="bio">{{ profileSummary }}</p>
          <hr />
          <ul class="checklist">
            <li><span>✓</span> Becomes the description on your profile</li>
            <li><span>✓</span> Sets your starting maturity per concept</li>
            <li><span>✓</span> Personalizes the agent's explanations</li>
          </ul>
        </section>

        <button class="btn primary wide" @click="goTo(2)">Continue to goal &amp; skills →</button>
        <p class="hint">You can come back and edit this at any time.</p>
      </aside>
    </div>

    <div v-else class="layout">
      <div class="stack">
        <section class="recap">
          <div class="recap-copy">
            <p class="eyebrow">Your experience</p>
            <p class="recap-text">{{ profileSummary }}</p>
          </div>
          <button class="text-btn" @click="goTo(1)">Edit</button>
        </section>

        <section class="block">
          <p class="eyebrow">3 · Your goal</p>
          <div class="goals">
            <button
              v-for="option in GOALS"
              :key="option.id"
              class="goal"
              :class="{ selected: goalId === option.id }"
              :aria-pressed="goalId === option.id"
              @click="goalId = option.id"
            >
              <strong>{{ option.title }}</strong>
              <span>{{ option.detail }}</span>
            </button>
          </div>

          <label v-if="goalId === 'custom'" class="field">
            <span>Your goal</span>
            <input v-model="customGoal" maxlength="120" placeholder="e.g. ship a Terraform module for my team" />
          </label>
        </section>

        <section class="block">
          <div class="block-head">
            <p class="eyebrow">4 · What you already use</p>
            <span class="hint">level 1–5 = maturity</span>
          </div>

          <div v-if="suggested.length" class="suggested">
            <span class="suggested-label">Start with:</span>
            <button v-for="skill in suggested" :key="skill.id" class="chip" @click="addSkill(skill)">
              + {{ skill.name }}
            </button>
          </div>

          <SkillBrowser
            :skills="skills"
            :selected-ids="selectedIds"
            :loading="status === 'loading'"
            :error="error"
            @add="addSkill"
            @retry="load"
          />
        </section>

        <section class="block">
          <div class="block-head">
            <p class="eyebrow">Selected · {{ selected.length }}</p>
            <button v-if="selected.length" class="text-btn" @click="clearSkills">Clear</button>
          </div>

          <div v-if="selected.length" class="selected-list">
            <SelectedSkillCard
              v-for="item in selected"
              :key="item.id"
              :skill="item"
              @set-level="setLevel"
              @remove="removeSkill"
            />
          </div>
          <p v-else class="empty">No skills yet. Add a few — or start from zero below.</p>
        </section>
      </div>

      <aside class="rail">
        <section class="summary-card">
          <p class="eyebrow">Your bridge</p>
          <p class="summary-title">{{ stack.label }}</p>
          <p class="muted small">{{ stack.tagline }}</p>
          <hr />
          <p class="big">{{ selected.length }} {{ selected.length === 1 ? 'skill' : 'skills' }}</p>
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

        <button class="btn primary wide" :disabled="!canSubmit || submitting" @click="submit">
          {{ submitting ? 'Building your journey…' : 'Build my journey →' }}
        </button>

        <button class="btn ghost wide" :disabled="submitting" @click="goTo(1)">
          ← Back to experience
        </button>

        <label class="zero">
          <input v-model="fromZero" type="checkbox" :disabled="submitting" />
          <span>I'm completely new to Terraform</span>
        </label>

        <p v-if="submitError" class="error" role="alert">{{ submitError }}</p>
        <p v-else-if="!canSubmit" class="hint">
          Pick at least one skill{{ customGoalMissing ? ' and type your goal' : '' }}.
        </p>

        <p class="privacy">
          No account needed. Your draft stays in this browser. Nothing is sent until you build the
          journey.
        </p>
      </aside>
    </div>
  </section>
</template>

<style scoped>
.view {
  display: grid;
  gap: var(--space-5);
}

.hero {
  display: grid;
  gap: var(--space-2);
  max-width: 760px;
}

.hero h1 {
  font-size: clamp(34px, 5.5vw, 58px);
}

.lede {
  margin: 0;
  max-width: 60ch;
  color: var(--muted);
  font-size: 15px;
}

.steps {
  display: flex;
  align-items: stretch;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}

.steps li {
  display: flex;
  align-items: center;
  gap: 9px;
  flex: 1;
  padding: 9px 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  color: var(--muted);
}

.steps li.on {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--ink);
}

.steps li.done {
  border-color: #b9dfc4;
  background: var(--done-soft);
  color: var(--ink);
}

.steps .num {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  border-radius: 50%;
  background: var(--paper-2);
  border: 1px solid var(--line);
  font-size: 11px;
  font-weight: 800;
}

.steps li.on .num {
  background: var(--accent);
  border-color: var(--accent);
  color: #f7fffd;
}

.steps li.done .num {
  background: var(--done);
  border-color: var(--done);
  color: #f7fffd;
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

.block {
  display: grid;
  gap: var(--space-3);
}

.block-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
}

.stacks {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: var(--space-2);
}

.stack-card {
  display: grid;
  gap: 3px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--paper);
  text-align: left;
  box-shadow: var(--shadow);
  transition: border-color 150ms ease-out, transform 150ms ease-out;
}

.stack-card:hover {
  transform: translateY(-2px);
  border-color: var(--line-strong);
}

.stack-card.selected {
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent), var(--shadow);
}

.stack-short {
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

.stack-card strong {
  font-size: 13px;
  line-height: 1.2;
}

.stack-card > span:last-child {
  color: var(--muted);
  font-size: 11px;
  line-height: 1.3;
}

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: var(--space-4);
  align-items: start;
}

.stack {
  display: grid;
  gap: var(--space-4);
  min-width: 0;
}

.goals {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-2);
}

.goal {
  display: grid;
  gap: 3px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  text-align: left;
}

.goal strong {
  font-size: 13px;
}

.goal span {
  color: var(--muted);
  font-size: 11.5px;
}

.goal:hover {
  border-color: var(--line-strong);
}

.goal.selected {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.suggested {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.suggested-label {
  color: var(--faint);
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.chip {
  padding: 4px 10px;
  border: 1px solid #b6dcd4;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 11.5px;
  font-weight: 600;
}

.chip:hover {
  background: #c7e6df;
}

.field {
  display: grid;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.field input,
.field textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--paper);
  color: var(--ink);
  font-size: 13px;
  resize: vertical;
}

.field input::placeholder,
.field textarea::placeholder {
  color: var(--faint);
}

.selected-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-2);
}

.empty {
  margin: 0;
  padding: 16px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--muted);
  font-size: 12.5px;
  text-align: center;
}

.text-btn {
  border: 0;
  background: transparent;
  color: var(--accent);
  font-size: 12px;
  font-weight: 600;
}

.rail {
  position: sticky;
  top: 92px;
  display: grid;
  gap: var(--space-3);
}

.summary-card {
  display: grid;
  gap: 5px;
  padding: var(--space-4);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--paper);
  box-shadow: var(--shadow);
}

.summary-title {
  margin: 2px 0 0;
  font-family: var(--serif);
  font-size: 20px;
}

.bio {
  margin: 4px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.55;
}

.recap {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: var(--space-3);
  padding: 14px 16px;
  border: 1px solid #b6dcd4;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
}

.recap-copy {
  display: grid;
  gap: 4px;
}

.recap-text {
  margin: 0;
  color: var(--ink-soft);
  font-size: 12.5px;
  line-height: 1.5;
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

.wide {
  width: 100%;
}

.zero {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--muted);
  font-size: 12px;
}

.privacy {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #c3d2f5;
  border-radius: var(--radius-sm);
  background: var(--learn-soft);
  color: var(--learn);
  font-size: 11.5px;
}

.hint {
  margin: 0;
  color: var(--faint);
  font-size: 11px;
}

.error {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #e7b6b2;
  border-radius: var(--radius-sm);
  background: #fbe4e2;
  color: #7f1d1d;
  font-size: 12px;
}

@media (max-width: 1080px) {
  .stacks {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 960px) {
  .layout {
    grid-template-columns: 1fr;
  }

  .rail {
    position: static;
  }
}

@media (max-width: 680px) {
  .steps {
    flex-direction: column;
  }

  .stacks {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .goals,
  .selected-list {
    grid-template-columns: 1fr;
  }
}
</style>
