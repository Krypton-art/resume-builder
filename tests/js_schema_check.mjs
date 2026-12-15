import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const { normalizeDocument } = await import(
  pathToFileURL(path.join(root, 'static', 'builder', 'schema.js')).href
)
const fixture = JSON.parse(readFileSync(path.join(root, 'tests', 'fixtures', 'resume_v1.json'), 'utf8'))
const out = normalizeDocument(fixture)
const { normalizeEditorDocument } = await import(
  pathToFileURL(path.join(root, 'static', 'builder', 'schema.js')).href
)
const draft = normalizeEditorDocument({
  version: 1,
  contact: { website: 'https', linkedin: 'javascript:alert(1)' },
  skills: [],
})
const bareLinks = normalizeDocument({
  version: 1,
  contact: { linkedin: 'linkedin.com/in/ada', github: 'github.com/ada', website: 'www.example.com' },
  projects: [{ name: 'P', link: 'github.com/ada/engine', bullets: [] }],
})
const checks = [
  out.contact.website === '',
  !out.summary.includes('\u0000'),
  out.experience[0].id.length > 0,
  out.skills[0].category === 'Languages',
  draft.contact.website === 'https',
  draft.contact.linkedin === '',
  bareLinks.contact.linkedin === 'https://linkedin.com/in/ada',
  bareLinks.contact.github === 'https://github.com/ada',
  bareLinks.contact.website === 'https://www.example.com',
  bareLinks.projects[0].link === 'https://github.com/ada/engine',
]
if (!checks.every(Boolean)) {
  console.error('JS schema parity check failed', out)
  process.exit(1)
}
console.log('JS schema parity check passed')
