import assert from 'node:assert/strict'
import { parseToDocument } from '../static/builder/importers.js'

// Simulate the parser -> builder handoff: payload is JSON-serialized into
// sessionStorage on "/", then parsed back and converted on "/builder".
const payload = {
  parsed: {
    contact: { name: 'Jane Doe', email: 'jane@example.com', phone: '+1 555 123 4567', location: 'Austin, TX' },
    skills: { by_category: { Languages: ['Python'] }, all: ['Python'] },
    education: [{ degree: 'B.S.', institution: 'MIT', year: '2019', gpa: null }],
    experience: { entries: [{ role: 'Engineer', company: 'Acme', dates: '2020 - Present', bullets: ['Built APIs.'] }] },
  },
}

const roundTripped = JSON.parse(JSON.stringify(payload))
const doc = parseToDocument(roundTripped)

assert.equal(doc.contact.name, 'Jane Doe')
assert.equal(doc.contact.email, 'jane@example.com')
assert.equal(doc.experience[0].role, 'Engineer')
assert.equal(doc.experience[0].start, '2020')
assert.equal(doc.education[0].institution, 'MIT')
assert.deepEqual(doc.skills[0].items, ['Python'])

console.log('JS handoff payload check passed')
