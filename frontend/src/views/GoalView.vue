<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import BuildSummaryCard from '../components/intake/BuildSummaryCard.vue'
import GoalPicker from '../components/intake/GoalPicker.vue'
import JourneyBuildOverlay from '../components/intake/JourneyBuildOverlay.vue'
import RecapBar from '../components/intake/RecapBar.vue'
import SelectedSkills from '../components/intake/SelectedSkills.vue'
import SkillSuggestions from '../components/intake/SkillSuggestions.vue'
import PageHero from '../components/ui/PageHero.vue'
import SkillBrowser from '../components/SkillBrowser.vue'
import StepNav from '../components/StepNav.vue'
import { useProfileDraft } from '../composables/useProfileDraft'
import { useSkills } from '../composables/useSkills'
import { GOALS } from '../lib/goals'
import type { Skill } from '../types/skill'

const router = useRouter()

const {
  stack,
  profileSummary,
  selected,
  selectedIds,
  strongest,
  goal,
  goalId,
  customGoal,
  fromZero,
  canSubmit,
  customGoalMissing,
  submitting,
  submitError,
  submitPhase,
  addSkill,
  removeSkill,
  setLevel,
  clearSkills,
  submit,
} = useProfileDraft()

const showOverlay = ref(false)

const { skills, status, error, load } = useSkills()

const suggested = computed(() =>
  stack.value.skills
    .map((id) => skills.value.find((skill) => skill.id === id))
    .filter(
      (skill): skill is Skill => skill !== undefined && !selectedIds.value.includes(skill.id),
    ),
)

async function buildJourney(): Promise<void> {
  if (submitting.value) return
  // Keep the overlay up long enough to read — the API is fast, the story matters.
  const started = Date.now()
  showOverlay.value = true
  try {
    const id = await submit()
    const elapsed = Date.now() - started
    await new Promise((resolve) => setTimeout(resolve, Math.max(0, 3600 - elapsed)))
    if (id !== null) {
      await router.push({ name: 'journey' })
    }
  } finally {
    showOverlay.value = false
  }
}
</script>

<template>
  <section class="view">
    <PageHero
      eyebrow="Terraform, in your language"
      title="Where do you want to go?"
      lede="Now choose your goal and the skills you use. We turn that experience into a measurable journey instead of a beginner course."
    />

    <StepNav active="goal" />

    <div class="layout">
      <div class="stack">
        <RecapBar :summary="profileSummary" />

        <section class="block">
          <p class="eyebrow">3 · Your goal</p>
          <GoalPicker v-model="goalId" v-model:customGoal="customGoal" :goals="GOALS" />
        </section>

        <section class="block">
          <div class="block-head">
            <p class="eyebrow">4 · What you already use</p>
            <span class="hint">level 1–5 = maturity</span>
          </div>

          <SkillSuggestions v-if="suggested.length" :skills="suggested" @add="addSkill" />

          <SkillBrowser
            :skills="skills"
            :selected-ids="selectedIds"
            :loading="status === 'loading'"
            :error="error"
            @add="addSkill"
            @retry="load"
          />
        </section>

        <SelectedSkills
          :selected="selected"
          @set-level="setLevel"
          @remove="removeSkill"
          @clear="clearSkills"
        />
      </div>

      <aside class="rail">
        <BuildSummaryCard
          :stack-label="stack.label"
          :tagline="stack.tagline"
          :selected-count="selected.length"
          :strongest="strongest"
        />

        <button class="btn primary wide" :disabled="!canSubmit || submitting" @click="buildJourney">
          {{ submitting ? 'Building your journey…' : 'Build my journey →' }}
        </button>

        <RouterLink class="btn ghost wide" to="/experience">← Back to experience</RouterLink>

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

    <Teleport to="body">
      <JourneyBuildOverlay
        v-if="showOverlay"
        :stack-label="stack.label"
        :goal-title="goal.title"
        :skill-count="selected.length"
        :strongest-name="strongest?.name"
        :phase="submitPhase === 'idle' ? 'analysis' : submitPhase"
      />
    </Teleport>
  </section>
</template>

<style scoped src="../styles/intake.css"></style>
