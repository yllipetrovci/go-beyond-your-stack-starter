import { computed, ref, watch } from 'vue'

import { ApiError, createAnalysis, createProfile } from '../api/client'
import { describeExperience } from '../lib/experience'
import { GOALS } from '../lib/goals'
import { isStackId, stackById } from '../lib/stacks'
import { loadJson, saveJson } from '../lib/storage'
import type { Goal, GoalId, ProfilePayload } from '../types/profile'
import type { SelectedSkill, Skill, SkillLevel } from '../types/skill'

export const DRAFT_KEY = 'bridgeform.profile.v2'
export const ANALYSIS_KEY = 'bridgeform.analysisId'
export const REQUEST_KEY = 'bridgeform.analysisRequest'

export interface ProfileDraft {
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

// One module-level draft shared by every intake route, so navigating between
// steps (which mounts a different view) never loses what the learner typed.
const draft = loadDraft()

const stackId = ref(draft.stackId)
const goalId = ref<GoalId>(draft.goalId)
const customGoal = ref(draft.customGoal)
const notes = ref(draft.notes)
const fromZero = ref(draft.fromZero)
const selected = ref<SelectedSkill[]>(draft.skills)

const submitting = ref(false)
const submitError = ref('')
const submitPhase = ref<'idle' | 'profile' | 'analysis'>('idle')

const stack = computed(() => stackById(stackId.value))
const profileSummary = computed(() =>
  describeExperience(stackId.value, notes.value, selected.value),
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

/**
 * Persist the profile and its analysis, then return the analysis id.
 * Returns null when the request was rejected; the view stays on the form.
 */
async function submit(): Promise<number | null> {
  if (!canSubmit.value || submitting.value) return null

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
  submitPhase.value = 'profile'

  try {
    const profile = await createProfile(request)
    submitPhase.value = 'analysis'
    const analysis = await createAnalysis(profile.id, stackId.value)
    saveJson(ANALYSIS_KEY, analysis.id)
    saveJson(REQUEST_KEY, request)
    return analysis.id
  } catch (cause) {
    submitError.value = messageFor(cause)
    return null
  } finally {
    submitting.value = false
    submitPhase.value = 'idle'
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

export function useProfileDraft() {
  return {
    stackId,
    goalId,
    customGoal,
    notes,
    fromZero,
    selected,
    submitting,
    submitError,
    submitPhase,
    stack,
    profileSummary,
    selectedIds,
    strongest,
    goal,
    goalPayload,
    canAnalyze,
    customGoalMissing,
    canSubmit,
    addSkill,
    removeSkill,
    setLevel,
    clearSkills,
    submit,
  }
}
