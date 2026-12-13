export interface Anchor {
  stack_id: string
  label: string
  snippet: string
  note: string
}

export interface ConceptBridge {
  code: string
  title: string
  domain: string
  idea: string
  boundary: string
  plain: string
  anchor: Anchor | null
  anchors: Anchor[]
}

export interface BridgeList {
  stack_id: string
  items: ConceptBridge[]
}

export interface Stack {
  id: string
  label: string
  short: string
  tagline: string
  skills: number[]
}

export interface StackList {
  items: Stack[]
}
