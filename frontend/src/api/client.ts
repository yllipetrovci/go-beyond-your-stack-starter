import type {
  Analysis,
  ConceptCheck,
  ConceptCheckAnswer,
  ConceptPatch,
  LessonCheckPass,
} from '../types/analysis'
import type { AgentBridge, AgentQuiz, AgentTracks, AgentChat, ChatSession } from '../types/agent'
import type { BridgeList, ConceptBridge, StackList } from '../types/concept'
import type { Health } from '../types/health'
import type { ProfilePayload } from '../types/profile'
import type { SkillListResponse } from '../types/skill'

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

const baseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (init.body !== undefined) headers['Content-Type'] = 'application/json'

  const response = await fetch(`${baseUrl}${path}`, { ...init, headers })

  if (!response.ok) {
    throw new ApiError(await errorMessage(response), response.status)
  }

  return (await response.json()) as T
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') return body.detail
  } catch {
    // Fall through to the status message.
  }
  return `Request failed with ${response.status}`
}

export function getHealth(): Promise<Health> {
  return request<Health>('/health')
}

export interface SkillQuery {
  parentId?: number
  q?: string
}

export function getSkills(query: SkillQuery = {}): Promise<SkillListResponse> {
  const search = new URLSearchParams()
  if (query.parentId !== undefined) search.set('parent_id', String(query.parentId))
  if (query.q) search.set('q', query.q)

  const suffix = search.toString() ? `?${search.toString()}` : ''
  return request<SkillListResponse>(`/api/skills${suffix}`)
}

export interface ProfileCreate {
  name: string
  goal_id: string
  goal_title: string
  goal_detail: string
  stack_id: string
  from_zero: boolean
  notes: string
  skills: Array<{ skill_id: number; name: string; level: number }>
}

export interface Profile {
  id: number
  name: string
  goal_id: string
  goal_title: string
  goal_detail: string
  stack_id: string
  from_zero: boolean
  notes: string
  created_at: string
  skills: Array<{ id: number; skill_id: number | null; name: string; level: number; source: string }>
}

export function createProfile(payload: ProfilePayload): Promise<Profile> {
  const body: ProfileCreate = {
    name: '',
    goal_id: payload.goal.id,
    goal_title: payload.goal.title,
    goal_detail: payload.goal.detail,
    stack_id: payload.stackId,
    from_zero: payload.fromZero,
    notes: payload.notes,
    skills: payload.skills.map((skill) => ({
      skill_id: skill.id,
      name: skill.name,
      level: skill.level,
    })),
  }

  return request<Profile>('/api/profiles', { method: 'POST', body: JSON.stringify(body) })
}

export function createAnalysis(profileId: number, stackId?: string): Promise<Analysis> {
  const body: { profile_id: number; stack_id?: string } = { profile_id: profileId }
  if (stackId) body.stack_id = stackId
  return request<Analysis>('/api/analyses', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function getAnalysis(analysisId: number): Promise<Analysis> {
  return request<Analysis>(`/api/analyses/${analysisId}`)
}

export function patchConcept(
  analysisId: number,
  conceptCode: string,
  patch: ConceptPatch,
): Promise<Analysis> {
  return request<Analysis>(`/api/analyses/${analysisId}/concepts/${conceptCode}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  })
}

export function advanceConcept(
  analysisId: number,
  conceptCode: string,
  delta = 1,
  pass?: LessonCheckPass,
): Promise<Analysis> {
  const body: { delta: number; check_id?: string; answer_index?: number } = { delta }
  if (pass) {
    body.check_id = pass.checkId
    body.answer_index = pass.answerIndex
  }
  return request<Analysis>(`/api/analyses/${analysisId}/concepts/${conceptCode}/progress`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function createConceptCheck(
  analysisId: number,
  conceptCode: string,
): Promise<ConceptCheck> {
  return request<ConceptCheck>(
    `/api/analyses/${analysisId}/concepts/${encodeURIComponent(conceptCode)}/check`,
    { method: 'POST' },
  )
}

export function answerConceptCheck(
  analysisId: number,
  conceptCode: string,
  checkId: string,
  answerIndex: number,
): Promise<ConceptCheckAnswer> {
  return request<ConceptCheckAnswer>(
    `/api/analyses/${analysisId}/concepts/${encodeURIComponent(conceptCode)}/check/${encodeURIComponent(checkId)}/answer`,
    { method: 'POST', body: JSON.stringify({ answer_index: answerIndex }) },
  )
}

export function getStacks(): Promise<StackList> {
  return request<StackList>('/api/stacks')
}

export function getBridges(stackId: string): Promise<BridgeList> {
  return request<BridgeList>(`/api/concepts?stack=${encodeURIComponent(stackId)}`)
}

export function getBridge(conceptCode: string, stackId: string): Promise<ConceptBridge> {
  return request<ConceptBridge>(
    `/api/concepts/${encodeURIComponent(conceptCode)}/bridge?stack=${encodeURIComponent(stackId)}`,
  )
}

export function agentExplain(
  conceptCode: string,
  stackId: string,
  notes = '',
): Promise<AgentBridge> {
  return request<AgentBridge>('/api/agent/explain', {
    method: 'POST',
    body: JSON.stringify({ concept_code: conceptCode, stack_id: stackId, notes }),
  })
}

export function agentQuiz(conceptCode: string, stackId: string): Promise<AgentQuiz> {
  return request<AgentQuiz>('/api/agent/quiz', {
    method: 'POST',
    body: JSON.stringify({ concept_code: conceptCode, stack_id: stackId }),
  })
}

export function agentTracks(
  goalId: string,
  goalTitle: string,
  stackId: string,
  notes = '',
): Promise<AgentTracks> {
  return request<AgentTracks>('/api/agent/tracks', {
    method: 'POST',
    body: JSON.stringify({ goal_id: goalId, goal_title: goalTitle, stack_id: stackId, notes }),
  })
}

export interface AgentChatSend {
  analysisId: number
  message: string
  conceptCode?: string
  conversationId?: string
}

export function agentChat(payload: AgentChatSend): Promise<AgentChat> {
  const body: Record<string, unknown> = {
    analysis_id: payload.analysisId,
    message: payload.message,
  }
  if (payload.conceptCode) body.concept_code = payload.conceptCode
  if (payload.conversationId) body.conversation_id = payload.conversationId
  return request<AgentChat>('/api/agent/chat', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export interface AgentChatStreamEvents {
  onStatus?: (message: string) => void
  onMeta?: (meta: {
    mode: AgentChat['mode']
    conversation_id: string
    diagram: AgentChat['diagram']
    quiz: AgentChat['quiz']
    followups: string[]
  }) => void
  onToken?: (text: string) => void
  onDone?: (chat: AgentChat) => void
}

export async function agentChatStream(
  payload: AgentChatSend,
  events: AgentChatStreamEvents = {},
  signal?: AbortSignal,
): Promise<AgentChat> {
  const body: Record<string, unknown> = {
    analysis_id: payload.analysisId,
    message: payload.message,
  }
  if (payload.conceptCode) body.concept_code = payload.conceptCode
  if (payload.conversationId) body.conversation_id = payload.conversationId

  const response = await fetch(`${baseUrl}/api/agent/chat/stream`, {
    method: 'POST',
    headers: { Accept: 'text/event-stream', 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
  if (!response.ok) throw new ApiError(await errorMessage(response), response.status)
  if (!response.body) throw new ApiError('Streaming is not supported in this browser', 0)

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let reply = ''
  let lastDone: AgentChat | null = null

  const dispatch = (raw: string) => {
    if (!raw.startsWith('data:')) return
    const json = raw.slice(5).trim()
    if (!json) return
    let event: Record<string, unknown>
    try {
      event = JSON.parse(json) as Record<string, unknown>
    } catch {
      return
    }
    const type = event.type as string
    if (type === 'status' && typeof event.message === 'string') events.onStatus?.(event.message)
    else if (type === 'meta')
      events.onMeta?.({
        mode: (event.mode as AgentChat['mode']) ?? 'fallback',
        conversation_id: String(event.conversation_id ?? ''),
        diagram: (event.diagram as AgentChat['diagram']) ?? null,
        quiz: (event.quiz as AgentChat['quiz']) ?? null,
        followups: Array.isArray(event.followups) ? (event.followups as string[]) : [],
      })
    else if (type === 'token' && typeof event.text === 'string') {
      reply += event.text as string
      events.onToken?.(event.text as string)
    } else if (type === 'done') {
      lastDone = {
        mode: (event.mode as AgentChat['mode']) ?? 'fallback',
        conversation_id: String(event.conversation_id ?? ''),
        reply: String(event.reply ?? reply),
        diagram: (event.diagram as AgentChat['diagram']) ?? null,
        quiz: (event.quiz as AgentChat['quiz']) ?? null,
        suggested_followups: Array.isArray(event.followups)
          ? (event.followups as string[])
          : [],
        compacted: Boolean(event.compacted),
        history: Array.isArray(event.history) ? (event.history as AgentChat['history']) : [],
        error: null,
      }
      events.onDone?.(lastDone)
    } else if (type === 'error' && typeof event.message === 'string') {
      throw new ApiError(event.message, 404)
    }
  }

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let boundary = buffer.indexOf('\n\n')
    while (boundary !== -1) {
      const chunk = buffer.slice(0, boundary).trim()
      buffer = buffer.slice(boundary + 2)
      for (const line of chunk.split('\n')) if (line.trim()) dispatch(line.trim())
      boundary = buffer.indexOf('\n\n')
    }
  }
  buffer += decoder.decode()
  for (const line of buffer.split('\n')) if (line.trim()) dispatch(line.trim())

  if (!lastDone) {
    // Provider closed the stream without a done frame — still return text.
    throw new ApiError('Stream ended before the reply was complete', 502)
  }
  return lastDone
}

export function resumeConversation(conversationId: string): Promise<AgentChat> {
  return request<AgentChat>(
    `/api/agent/conversations/${encodeURIComponent(conversationId)}`,
  )
}

export function listConversations(
  analysisId: number,
  conceptCode?: string,
): Promise<{ conversations: ChatSession[] }> {
  const params = new URLSearchParams({ analysis_id: String(analysisId) })
  if (conceptCode) params.set('concept_code', conceptCode)
  return request<{ conversations: ChatSession[] }>(
    `/api/agent/conversations?${params.toString()}`,
  )
}

export function deleteConversation(conversationId: string): Promise<{ removed: boolean }> {
  return request<{ removed: boolean }>(
    `/api/agent/conversations/${encodeURIComponent(conversationId)}`,
    { method: 'DELETE' },
  )
}
