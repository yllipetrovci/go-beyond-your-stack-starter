/** Minimal SVG sanitizer for agent-rendered diagrams.
 *
 * Server output is trusted-but-verified: this allowlist strips scripts, event
 * handlers, links and inline styles before anything reaches v-html.
 */

const ALLOWED_TAGS = new Set([
  'svg',
  'g',
  'rect',
  'circle',
  'ellipse',
  'line',
  'polyline',
  'polygon',
  'path',
  'text',
  'tspan',
  'defs',
  'marker',
  'lineargradient',
  'radialgradient',
  'stop',
  'title',
  'desc',
])

const ALLOWED_ATTRS = new Set([
  'xmlns',
  'viewbox',
  'role',
  'x',
  'y',
  'x1',
  'y1',
  'x2',
  'y2',
  'width',
  'height',
  'rx',
  'ry',
  'cx',
  'cy',
  'r',
  'd',
  'points',
  'fill',
  'stroke',
  'stroke-width',
  'stroke-dasharray',
  'stroke-linecap',
  'stroke-linejoin',
  'opacity',
  'font-size',
  'font-weight',
  'font-family',
  'text-anchor',
  'transform',
  'offset',
  'stop-color',
  'marker-start',
  'marker-end',
  'orient',
  'refx',
  'refy',
  'markerwidth',
  'markerheight',
])

export function sanitizeSvg(raw: string): string {
  if (!raw) return ''
  let doc: Document
  try {
    doc = new DOMParser().parseFromString(raw, 'image/svg+xml')
  } catch {
    return ''
  }
  if (doc.querySelector('parsererror')) return ''

  const root = doc.documentElement
  if (!root || root.tagName.toLowerCase() !== 'svg') return ''

  const clean = (node: Element): void => {
    for (const child of [...node.children]) {
      if (!ALLOWED_TAGS.has(child.tagName.toLowerCase())) {
        child.remove()
        continue
      }
      for (const attr of [...child.attributes]) {
        const name = attr.name.toLowerCase()
        if (!ALLOWED_ATTRS.has(name) || /^(javascript|data|vbscript):/i.test(attr.value)) {
          child.removeAttribute(attr.name)
        }
      }
      clean(child)
    }
  }

  for (const attr of [...root.attributes]) {
    const name = attr.name.toLowerCase()
    if (!ALLOWED_ATTRS.has(name)) root.removeAttribute(attr.name)
  }
  clean(root)
  return new window.XMLSerializer().serializeToString(root)
}
