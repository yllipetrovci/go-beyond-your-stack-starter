import { onMounted, ref } from 'vue'

import { ApiError, getSkills } from '../api/client'
import type { LoadStatus } from '../types/health'
import type { Skill } from '../types/skill'

// The catalog is static and shared by every route. Keeping it at module level
// means stepping back and forth between routes does not refetch 100 skills.
const skills = ref<Skill[]>([])
const status = ref<LoadStatus>('loading')
const error = ref('')
let inFlight: Promise<void> | null = null

async function load(): Promise<void> {
  if (inFlight) return inFlight

  status.value = 'loading'
  error.value = ''

  const pending = (async () => {
    try {
      const response = await getSkills()
      skills.value = response.items
      status.value = 'ready'
    } catch (cause) {
      error.value = messageFor(cause)
      status.value = 'error'
    } finally {
      inFlight = null
    }
  })()

  inFlight = pending
  return pending
}

export function useSkills() {
  onMounted(() => {
    if (status.value !== 'ready') void load()
  })

  return { skills, status, error, load }
}

function messageFor(cause: unknown): string {
  if (cause instanceof ApiError) return `The API answered with ${cause.status}.`
  return 'Could not reach the API. Is the backend running?'
}
