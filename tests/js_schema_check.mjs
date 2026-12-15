import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const { normalizeDocument } = await import(
  pathToFileURL(path.join(root, 'static', 'builder', 'schema.js')).href
)
const fixture = JSON.parse(readFileSync(path.join(root, 'tests', 'fixtures', 'resume_v1.json'), 'utf8'))
const out = normalizeDocument(fixture)
const checks = [
  out.contact.website === '',
  !out.summary.includes('\u0000'),
  out.experience[0].id.length > 0,
  out.skills[0].category === 'Languages',
]
if (!checks.every(Boolean)) {
  console.error('JS schema parity check failed', out)
  process.exit(1)
}
console.log('JS schema parity check passed')
