import type { AnalysisConcept, ConceptTrack } from '../types/analysis'

export type LessonState = 'done' | 'current' | 'ready' | 'locked'

export interface LearningTrack {
  track: ConceptTrack
  title: string
  detail: string
  icon: string
}

export const LEARNING_TRACKS: readonly LearningTrack[] = [
  {
    track: 'foundations',
    title: 'Foundations',
    detail: 'Language, workflow and state — the ground everything stands on',
    icon: '🧱',
  },
  {
    track: 'security',
    title: 'Security',
    detail: 'Identity, access and safe defaults — least privilege everywhere',
    icon: '🔒',
  },
  {
    track: 'scale',
    title: 'Scale & performance',
    detail: 'Networking, regions and reuse — build for growth and speed',
    icon: '📈',
  },
  {
    track: 'cost',
    title: 'Cost & lifecycle',
    detail: 'Plan, apply, destroy — ship without surprise bills',
    icon: '💰',
  },
]

export function toCodeMap(concepts: AnalysisConcept[]): Map<string, AnalysisConcept> {
  return new Map(concepts.map((concept) => [concept.code, concept]))
}

export function isMastered(concept: AnalysisConcept): boolean {
  return concept.progress >= 1
}

export function isAvailable(
  concept: AnalysisConcept,
  byCode: Map<string, AnalysisConcept>,
): boolean {
  return unmetPrerequisites(concept, byCode).length === 0
}

export function unmetPrerequisites(
  concept: AnalysisConcept,
  byCode: Map<string, AnalysisConcept>,
): AnalysisConcept[] {
  return concept.prerequisites
    .map((code) => byCode.get(code))
    .filter((item): item is AnalysisConcept => item !== undefined && !isMastered(item))
}

export function currentLesson(
  concepts: AnalysisConcept[],
  byCode: Map<string, AnalysisConcept>,
): AnalysisConcept | null {
  return (
    concepts.find((concept) => !isMastered(concept) && isAvailable(concept, byCode)) ?? null
  )
}

export function lessonState(
  concept: AnalysisConcept,
  byCode: Map<string, AnalysisConcept>,
  nextCode: string | null,
): LessonState {
  if (isMastered(concept)) return 'done'
  if (concept.code === nextCode) return 'current'
  if (!isAvailable(concept, byCode)) return 'locked'
  return 'ready'
}

export function stateLabel(state: LessonState): string {
  if (state === 'done') return 'Mastered'
  if (state === 'current') return 'Next up'
  if (state === 'locked') return 'Locked'
  return 'Ready'
}

export function trackTitle(track: string): string {
  return LEARNING_TRACKS.find((item) => item.track === track)?.title ?? track
}

export function moduleProgress(concepts: AnalysisConcept[]): {
  done: number
  total: number
  pct: number
} {
  const total = concepts.length
  const done = concepts.filter(isMastered).length
  return { done, total, pct: total === 0 ? 0 : Math.round((done / total) * 100) }
}
