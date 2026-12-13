import type { SelectedSkill } from '../types/skill'

// One line per background, so the generated profile reads like a person wrote it.
const ROLES: Record<string, string> = {
  typescript: 'a TypeScript / React developer',
  python: 'a Python / Django developer',
  java: 'a Java / Spring developer',
  csharp: 'a C# / .NET developer',
  docker: 'a Docker / Kubernetes practitioner',
}

/**
 * Turn the intake answers into a short, readable description of the learner.
 * Deterministic on purpose: the same answers always produce the same profile.
 */
export function describeExperience(
  stackId: string,
  notes: string,
  skills: SelectedSkill[],
): string {
  const sentences = [`You come in as ${ROLES[stackId] ?? 'a developer'}.`]

  const strongest = [...skills].sort((a, b) => b.level - a.level).slice(0, 3)
  if (strongest.length > 0) {
    sentences.push(`You already work with ${joinList(strongest.map((skill) => skill.name))}.`)
    const top = strongest[0]
    if (top && top.level >= 4) {
      sentences.push(`You are most confident in ${top.name}.`)
    }
  }

  const note = notes.trim()
  if (note) sentences.push(`In your own words: “${truncate(note, 170)}”.`)

  sentences.push(
    'Bridgeform starts you from what transfers and shows only the climb that is genuinely new.',
  )
  return sentences.join(' ')
}

function joinList(items: string[]): string {
  if (items.length <= 1) return items[0] ?? ''
  if (items.length === 2) return `${items[0]} and ${items[1]}`
  return `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`
}

function truncate(value: string, max: number): string {
  if (value.length <= max) return value
  return `${value.slice(0, max - 1).trimEnd()}…`
}
