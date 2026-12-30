import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const root = new URL('../', import.meta.url)
const baseCss = readFileSync(new URL('static/style.css', root), 'utf8')
const builderCss = readFileSync(new URL('static/builder.css', root), 'utf8')

function tokens(css, selector) {
  const start = css.indexOf(selector)
  assert.ok(start >= 0, `missing selector ${selector}`)
  const blockStart = css.indexOf('{', start)
  const blockEnd = css.indexOf('}', blockStart)
  const map = {}
  for (const match of css.slice(blockStart, blockEnd).matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
    map[match[1]] = match[2].toLowerCase()
  }
  return map
}

function channel(hex) {
  const value = parseInt(hex.slice(1), 16)
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255]
}

function luminance(hex) {
  const [r, g, b] = channel(hex).map(v => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [la, lb] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (la + 0.05) / (lb + 0.05)
}

const base = tokens(baseCss, ':root')
const builder = tokens(builderCss, '.builder-shell')
const merged = { ...base, ...builder }

const pairs = [
  ['text on surface', merged.text, merged.surface, 4.5],
  ['muted on surface', merged.muted, merged.surface, 4.5],
  ['muted on surface-subtle', merged.muted, merged['surface-subtle'], 4.5],
  ['accent on surface', merged.accent, merged.surface, 4.5],
  ['success on surface', merged.success, merged.surface, 4.5],
  ['danger on surface', merged.danger, merged.surface, 4.5],
  ['ink on panel', merged.ink, merged.panel, 4.5],
  ['ink-soft on panel', merged['ink-soft'], merged.panel, 4.5],
  ['builder muted on panel', merged['builder-muted'] || merged['muted'], merged.panel, 4.5],
  ['white on blue', merged['on-accent'], merged.blue, 4.5],
  ['white on blue-deep', merged['on-accent'], merged['blue-deep'], 4.5],
  ['teal-ink on teal-soft', merged['teal-ink'], merged['teal-soft'], 4.5],
  ['amber-ink on amber-soft', merged['amber-ink'], merged['amber-soft'], 4.5],
  ['red on red-soft', merged.red, merged['red-soft'], 4.5],
]

for (const [label, fg, bg, minimum] of pairs) {
  assert.ok(fg && bg, `missing color token for ${label}`)
  const ratio = contrast(fg, bg)
  assert.ok(ratio >= minimum, `${label}: ${fg} on ${bg} is ${ratio.toFixed(2)}:1, need ${minimum}:1`)
}

// Shared non-color tokens exist so spacing, radii, and motion stay consistent.
for (const token of ['space-1', 'space-2', 'space-3', 'radius-sm', 'radius-md', 'radius-lg', 'focus-ring', 'transition-fast']) {
  assert.ok(base[token] || baseCss.includes(`--${token}:`), `style.css should define --${token}`)
}
assert.ok(baseCss.includes('prefers-reduced-motion'), 'style.css should respect prefers-reduced-motion')
assert.ok(baseCss.includes(':focus-visible'), 'style.css should style keyboard focus')
assert.ok(builderCss.includes('prefers-reduced-motion'), 'builder.css should respect prefers-reduced-motion')

console.log('JS contrast and token check passed')
