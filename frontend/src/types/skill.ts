export interface Skill {
  id: number
  name: string
  parent_id: number | null
}

export interface SkillListResponse {
  total: number
  items: Skill[]
}

export type SkillLevel = 1 | 2 | 3 | 4 | 5

export interface SelectedSkill {
  id: number
  name: string
  level: SkillLevel
}

export const LEVELS: readonly SkillLevel[] = [1, 2, 3, 4, 5]

export const LEVEL_LABELS: Record<SkillLevel, string> = {
  1: 'Heard of',
  2: 'Can read',
  3: 'Can write with help',
  4: 'Can build alone',
  5: 'Can teach',
}
