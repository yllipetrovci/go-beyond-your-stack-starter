export type AgentMode = 'llm' | 'fallback'

export interface Quiz {
  question: string
  options: string[]
  answer: number
  explanation: string
}

export interface AgentBridge {
  mode: AgentMode
  concept_code: string
  idea: string
  anchor_label: string | null
  anchor_snippet: string | null
  anchor_note: string | null
  boundary: string
  personalized: string
  quiz: Quiz
  error: string | null
}

export interface AgentQuiz {
  mode: AgentMode
  quiz: Quiz
  error: string | null
}

export interface AgentTrackPlan {
  track: string
  priority: number
  reason: string
}

export interface AgentTracks {
  mode: AgentMode
  goal_id: string
  tracks: AgentTrackPlan[]
  error: string | null
}

export interface ChatDiagram {
  title: string
  svg: string
  drawio_xml: string
}

export interface ChatQuiz {
  question: string
  options: string[]
  answer: number
  explanation: string
}

export interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
  diagram: ChatDiagram | null
  quiz: ChatQuiz | null
}

export interface ChatSession {
  id: string
  analysis_id: number
  concept_code: string | null
  preview: string
  turn_count: number
  updated_at: string | null
}

export interface AgentChat {
  mode: AgentMode
  conversation_id: string
  reply: string
  diagram: ChatDiagram | null
  quiz: ChatQuiz | null
  suggested_followups: string[]
  compacted: boolean
  history: ChatTurn[]
  error: string | null
}
