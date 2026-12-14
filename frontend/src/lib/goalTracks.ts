import { agentTracks } from '../api/client'
import type { AgentTrackPlan } from '../types/agent'

/**
 * Where the track order for a goal comes from.
 *
 * Today this calls POST /api/agent/tracks, which returns a curated mock per
 * goal (mode="fallback"). When the real LLM is wired up, it answers that same
 * endpoint dynamically — this function does not change, only the server does.
 * If the call fails, we fall back to the neutral catalog order so the journey
 * never breaks.
 */
export interface GoalTrackPlan {
  /** Tracks sorted first → last for this goal. */
  order: string[]
  /** priority + reason per track, keyed by track id. */
  byTrack: Record<string, AgentTrackPlan>
  /** True once a real LLM (mode="llm") provides the plan. */
  dynamic: boolean
}

export async function fetchGoalTrackPlan(
  goalId: string,
  goalTitle: string,
  stackId: string,
  notes = '',
): Promise<GoalTrackPlan> {
  try {
    const response = await agentTracks(goalId, goalTitle, stackId, notes)
    const sorted = [...response.tracks].sort((a, b) => a.priority - b.priority)
    return {
      order: sorted.map((item) => item.track),
      byTrack: Object.fromEntries(sorted.map((item) => [item.track, item])),
      dynamic: response.mode === 'llm',
    }
  } catch {
    return { order: [], byTrack: {}, dynamic: false }
  }
}
