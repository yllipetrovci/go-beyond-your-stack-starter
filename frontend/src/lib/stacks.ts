import type { Stack } from '../types/concept'

// Kept in sync with backend/data/stacks.json so the intake screen renders even
// before the API answers. The server remains the authority on submit.
export const STACKS: readonly Stack[] = [
  {
    id: 'typescript',
    label: 'TypeScript / React',
    short: 'TS',
    tagline: 'Components, props and reconciliation',
    skills: [9, 26, 7, 33],
  },
  {
    id: 'python',
    label: 'Python / Django',
    short: 'Py',
    tagline: 'Models, migrations and packages',
    skills: [75, 57, 58, 430],
  },
  {
    id: 'java',
    label: 'Java / Spring',
    short: 'Java',
    tagline: 'Beans, Maven and JPA',
    skills: [56, 80],
  },
  {
    id: 'csharp',
    label: 'C# / .NET',
    short: 'C#',
    tagline: 'EF Core, DI and NuGet',
    skills: [91, 104, 156],
  },
  {
    id: 'docker',
    label: 'Docker / Kubernetes',
    short: 'K8s',
    tagline: 'Manifests, apply and desired state',
    skills: [13, 88],
  },
]

export function stackById(id: string): Stack {
  return STACKS.find((stack) => stack.id === id) ?? STACKS[0]!
}

export function isStackId(id: unknown): id is string {
  return typeof id === 'string' && STACKS.some((stack) => stack.id === id)
}
