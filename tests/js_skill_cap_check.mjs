import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const { normalizeDocument } = await import(
  pathToFileURL(path.join(root, 'static', 'builder', 'schema.js')).href
)
const doc = {
  version: 1,
  skills: [
    { category: 'Languages', items: Array.from({ length: 40 }, (_, i) => `s${i}`) },
    { category: 'Web & Frameworks', items: Array.from({ length: 40 }, (_, i) => `w${i}`) },
  ],
}
const out = normalizeDocument(doc)
const total = out.skills.reduce((n, s) => n + s.items.length, 0)
if (total !== 64 || out.skills.length !== 2 || out.skills[1].items.length !== 24) {
  console.error('JS skill cap mismatch', out.skills.map(s => [s.category, s.items.length]))
  process.exit(1)
}
console.log('JS skill cap check passed')
