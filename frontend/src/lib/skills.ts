import type { Skill } from '../types/skill'

export interface SkillGroup {
  root: Skill
  children: Skill[]
}

export function groupSkills(skills: Skill[]): SkillGroup[] {
  const children = new Map<number, Skill[]>()

  for (const skill of skills) {
    if (skill.parent_id === null) continue
    const siblings = children.get(skill.parent_id) ?? []
    siblings.push(skill)
    children.set(skill.parent_id, siblings)
  }

  return skills
    .filter((skill) => skill.parent_id === null)
    .map((root) => ({ root, children: children.get(root.id) ?? [] }))
    .sort((a, b) => a.root.name.localeCompare(b.root.name))
}

export function filterSkills(skills: Skill[], query: string): Skill[] {
  const needle = query.trim().toLocaleLowerCase()
  if (!needle) return []

  return skills
    .filter((skill) => skill.name.toLocaleLowerCase().includes(needle))
    .sort((a, b) => a.name.localeCompare(b.name))
}

export function buildParentIndex(skills: Skill[]): Map<number, string> {
  const index = new Map<number, string>()
  for (const skill of skills) index.set(skill.id, skill.name)
  return index
}

export function parentName(skill: Skill, index: Map<number, string>): string {
  if (skill.parent_id === null) return 'root skill'
  return index.get(skill.parent_id) ?? 'root skill'
}
