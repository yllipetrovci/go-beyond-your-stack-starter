import { createRouter, createWebHistory } from 'vue-router'

import { ANALYSIS_KEY } from '../composables/useProfileDraft'
import { loadJson } from '../lib/storage'
import ExperienceView from '../views/ExperienceView.vue'
import GoalView from '../views/GoalView.vue'
import JourneyView from '../views/JourneyView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: { name: 'experience' } },
    {
      path: '/experience',
      name: 'experience',
      component: ExperienceView,
    },
    {
      path: '/goal',
      name: 'goal',
      component: GoalView,
    },
    {
      path: '/journey',
      name: 'journey',
      component: JourneyView,
      beforeEnter: () =>
        loadJson<number | null>(ANALYSIS_KEY, null) === null ? { name: 'experience' } : true,
    },
    { path: '/:pathMatch(.*)*', redirect: { name: 'experience' } },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

export default router
