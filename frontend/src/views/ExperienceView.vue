<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import ExperienceSummaryCard from '../components/intake/ExperienceSummaryCard.vue'
import StackPicker from '../components/intake/StackPicker.vue'
import PageHero from '../components/ui/PageHero.vue'
import StepNav from '../components/StepNav.vue'
import { useProfileDraft } from '../composables/useProfileDraft'
import { STACKS } from '../lib/stacks'

const EXPERIENCE_HINTS: Record<string, string> = {
  typescript: 'e.g. I build React dashboards with hooks, TypeScript and a design system.',
  python: 'e.g. I build Django APIs, model data and ship migrations.',
  java: 'e.g. I build Spring Boot services with JPA, Maven and Docker.',
  csharp: 'e.g. I build .NET APIs with EF Core, DI and NuGet.',
  docker: 'e.g. I run Docker Compose stacks and deploy to Kubernetes with kubectl.',
}

const { stackId, notes, stack, profileSummary } = useProfileDraft()

const experiencePlaceholder = computed(
  () =>
    EXPERIENCE_HINTS[stackId.value] ??
    'e.g. what have you built, and what tools did you use?',
)
</script>

<template>
  <section class="view">
    <PageHero
      eyebrow="Terraform, in your language"
      title="First — what do you already know?"
      lede="Pick the technology you know best and describe your experience. We write it down as your starting profile, then every Terraform concept starts from what actually transfers."
    />

    <StepNav active="experience" />

    <div class="layout">
      <div class="stack">
        <section class="block">
          <div class="block-head">
            <p class="eyebrow">1 · Which technology do you know best?</p>
            <span class="hint">pick one — it anchors every analogy</span>
          </div>
          <StackPicker v-model="stackId" :stacks="STACKS" />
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
        <ExperienceSummaryCard :stack-label="stack.label" :summary="profileSummary" />
        <RouterLink class="btn primary wide" to="/goal">
          Continue to goal &amp; skills →
        </RouterLink>
        <p class="hint">You can come back and edit this at any time.</p>
      </aside>
    </div>
  </section>
</template>

<style scoped src="../styles/intake.css"></style>
