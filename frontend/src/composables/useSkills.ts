import { onMounted, ref } from 'vue'

import { ApiError, getSkills } from '../api/client'
import type { LoadStatus } from '../types/health'
import type { Skill } from '../types/skill'

export function useSkills() {
  const skills = ref<Skill[]>([])
  const status = ref<LoadStatus>('loading')
  const error = ref('')

  async function load(): Promise<void> {
    status.value = 'loading'
    error.value = ''

    try {
      const response = await getSkills()
      skills.value = response.items
      status.value = 'ready'
    } catch (cause) {
      error.value = messageFor(cause)
      status.value = 'error'
    }
  }

  onMounted(load)

  return { skills, status, error, load }
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return `The API answered with ${cause.status}.`
  return 'Could not reach the API. Is the backend running?'
}
