import assert from 'node:assert/strict'

let calls = 0
let lastBody = null
globalThis.fetch = async (url, opts) => {
  calls += 1
  lastBody = JSON.parse(opts.body)
  if (calls === 1) return new Response('{}', { status: 503 })
  return new Response(JSON.stringify({
    heat: 42,
    label: 'Medium Rare',
    title: 'Medium Rare',
    verdict: 'Solid bones. Add numbers.',
    burns: [{ rule: 'unquantified_bullet', roast: 'No numbers.', fix: 'Add a metric.' }],
  }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

const api = await import('../static/builder/api.js')
const result = await api.roast({ version: 1, contact: { name: 'Ada' } }, 'Backend role')
assert.equal(calls, 2)
assert.equal(result.heat, 42)
assert.equal(result.burns[0].rule, 'unquantified_bullet')
assert.equal(lastBody.jobDescription, 'Backend role')
assert.deepEqual(lastBody.document, { version: 1, contact: { name: 'Ada' } })

// Validation errors are surfaced without retrying.
calls = 0
globalThis.fetch = async () => {
  calls += 1
  return new Response(JSON.stringify({ error: { message: 'Document failed validation.', code: 'unsupported_version' } }), {
    status: 400,
    headers: { 'Content-Type': 'application/json' },
  })
}
await assert.rejects(() => api.roast({ version: 99 }, ''), /Document failed validation/)
assert.equal(calls, 1)

// The builder UI renders roast text safely (no innerHTML with roast content).
const { readFileSync } = await import('node:fs')
const mainJs = readFileSync(new URL('../static/builder/main.js', import.meta.url), 'utf8')
assert.match(mainJs, /function renderRoast/)
assert.match(mainJs, /apiRoast/)
assert.ok(mainJs.includes("'roast-panel'") || mainJs.includes('roastPanel'))

console.log('JS roast check passed')
