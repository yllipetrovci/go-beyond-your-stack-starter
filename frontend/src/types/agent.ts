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
