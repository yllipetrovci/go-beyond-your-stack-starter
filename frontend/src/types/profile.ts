import type { SelectedSkill } from './skill'

export type GoalId = 'aws-foundations' | 'interview' | 'migrate' | 'custom'

export interface Goal {
  id: GoalId
  title: string
  detail: string
}

export interface ProfilePayload {
  goal: Goal
  customGoal: string
  stackId: string
  skills: SelectedSkill[]
  notes: string
  fromZero: boolean
}
