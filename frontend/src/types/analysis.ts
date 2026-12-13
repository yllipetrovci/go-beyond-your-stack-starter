export type ConceptStatus = 'skip' | 'brushup' | 'learn'
export type Confidence = 'high' | 'medium' | 'low'
export type ConceptDomain = 'terraform' | 'aws'

export interface AnalysisConcept {
  code: string
  title: string
  domain: ConceptDomain
  effort_minutes: number
  status: ConceptStatus
  confidence: Confidence | null
  score: number
  rationale: string
  source_skill: string | null
  prerequisites: string[]
  overridden: boolean
  excluded: boolean
  start_maturity: number
  target_maturity: number
  current_maturity: number
  gap: number
  progress: number
  idea: string
  anchor_label: string | null
}

export interface AnalysisSummary {
  total_concepts: number
  skipped: number
  brushup: number
  learn: number
  excluded: number
  estimated_minutes: number
  total_minutes: number
  minutes_saved: number
  start_maturity: number
  current_maturity: number
  target_maturity: number
  progress_pct: number
  remaining_minutes: number
}

export interface Analysis {
  id: number
  profile_id: number
  created_at: string
  model: string
  stack_id: string
  summary: AnalysisSummary
  concepts: AnalysisConcept[]
}

export interface ConceptPatch {
  status?: ConceptStatus
  excluded?: boolean
}

export const STATUS_LABEL: Record<ConceptStatus, string> = {
  skip: 'Already know',
  brushup: 'Brush up',
  learn: 'Learn',
}

export const STATUS_TONE: Record<ConceptStatus, string> = {
  skip: 'done',
  brushup: 'brush',
  learn: 'learn',
}

export const MATURITY_LABELS: Record<number, string> = {
  0: 'Never seen',
  1: 'Heard of',
  2: 'Can read',
  3: 'With help',
  4: 'Build alone',
  5: 'Can teach',
}

export function maturityLabel(value: number): string {
  const rounded = Math.max(0, Math.min(5, Math.round(value)))
  return MATURITY_LABELS[rounded] ?? ''
}
