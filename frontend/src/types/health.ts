export interface Health {
  status: 'ok'
  name: string
  version: string
  environment: string
  llm: 'configured' | 'unconfigured'
  tracing: 'configured' | 'unconfigured'
}

export type LoadStatus = 'loading' | 'ready' | 'error'
