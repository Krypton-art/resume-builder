import assert from 'node:assert/strict'
import { parseToDocument } from '../static/builder/importers.js'

const payload = {
  parsed: {
    contact: { name: 'Jane Doe', email: 'jane@example.com' },
    summary: 'Machine learning engineer building NLP pipelines.',
    projects: [
      {
        name: 'Resume Classifier Service',
        link: 'https://github.com/example/resume-classifier',
        bullets: ['Built a Flask classifier API.'],
      },
    ],
    certifications: [
      { name: 'AWS Certified Cloud Practitioner', issuer: 'Amazon', year: '2023' },
    ],
    skills: { by_category: { Languages: ['Python'] }, all: ['Python'] },
    education: [],
    experience: { entries: [] },
  },
}

const doc = parseToDocument(payload)
assert.equal(doc.summary, 'Machine learning engineer building NLP pipelines.')
assert.equal(doc.projects.length, 1)
assert.equal(doc.projects[0].name, 'Resume Classifier Service')
assert.equal(doc.projects[0].link, 'https://github.com/example/resume-classifier')
assert.deepEqual(doc.projects[0].bullets, ['Built a Flask classifier API.'])
assert.equal(doc.certifications.length, 1)
assert.equal(doc.certifications[0].name, 'AWS Certified Cloud Practitioner')
assert.equal(doc.certifications[0].issuer, 'Amazon')
assert.equal(doc.certifications[0].year, '2023')

// Legacy payloads without the new fields still import with empty defaults.
const legacy = parseToDocument({ parsed: { contact: { name: 'A B' } } })
assert.equal(legacy.summary, '')
assert.deepEqual(legacy.projects, [])
assert.deepEqual(legacy.certifications, [])

console.log('JS importer completeness check passed')
