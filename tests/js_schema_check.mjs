import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

const root = new URL('../', import.meta.url)
const { normalizeDocument } = await import(pathToFileURL(new URL('static/builder/schema.js', root).pathname).href)
const fixture = JSON.parse(readFileSync(new URL('tests/fixtures/resume_v1.json', root), 'utf8'))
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
