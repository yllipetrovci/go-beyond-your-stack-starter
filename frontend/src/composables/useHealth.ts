import { onMounted, ref } from 'vue'

import { ApiError, getHealth } from '../api/client'
import type { Health, LoadStatus } from '../types/health'

export function useHealth() {
  const health = ref<Health | null>(null)
  const status = ref<LoadStatus>('loading')
  const error = ref('')

  async function load(): Promise<void> {
    status.value = 'loading'
    error.value = ''

    try {
      health.value = await getHealth()
      status.value = 'ready'
    } catch (cause) {
      error.value = cause instanceof ApiError ? `API error ${cause.status}` : 'API offline'
      status.value = 'error'
    }
  }

  onMounted(load)

  return { health, status, error, load }
}
