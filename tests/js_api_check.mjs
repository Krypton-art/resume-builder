import assert from 'node:assert/strict'

let calls = 0
globalThis.fetch = async () => {
  calls += 1
  return new Response(JSON.stringify({ score: 80, issues: [], revision: 1 }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

const api = await import('../static/builder/api.js')

// Identical consecutive review requests are deduped.
const doc = { version: 1, contact: { name: 'Ada' } }
const first = await api.review(doc, '', 1)
assert.equal(first.score, 80)
assert.equal(calls, 1)
const second = await api.review(doc, '', 1)
assert.equal(second, null)
assert.equal(calls, 1)

// Validation errors from the server are surfaced, not retried.
calls = 0
globalThis.fetch = async () => {
  calls += 1
  return new Response(JSON.stringify({ error: { message: 'Document failed validation.', code: 'bad_document' } }), {
    status: 400,
    headers: { 'Content-Type': 'application/json' },
  })
}
await assert.rejects(() => api.review({ version: 2 }, '', 2), /Document failed validation/)
assert.equal(calls, 1)

// A newer review aborts the older in-flight request; the stale result is ignored.
let handlers = []
globalThis.fetch = (url, opts) => new Promise((resolve, reject) => {
  handlers.push({ resolve, reject, opts })
  opts.signal?.addEventListener('abort', () => {
    reject(Object.assign(new Error('aborted'), { name: 'AbortError' }))
  })
})
const pending1 = api.review({ version: 1, contact: { name: 'One' } }, '', 10)
const pending2 = api.review({ version: 1, contact: { name: 'Two' } }, '', 11)
assert.equal(handlers.length, 2)
assert.equal(handlers[0].opts.signal.aborted, true)
handlers[1].resolve(new Response(JSON.stringify({ score: 90, issues: [], revision: 11 }), {
  status: 200,
  headers: { 'Content-Type': 'application/json' },
}))
const [r1, r2] = await Promise.all([pending1, pending2])
assert.equal(r1, null)
assert.equal(r2.score, 90)

// DOCX export sends the template, retries a transient 503, and returns bytes.
calls = 0
let lastBody = null
globalThis.fetch = async (url, opts) => {
  calls += 1
  lastBody = JSON.parse(opts.body)
  if (calls === 1) return new Response('{}', { status: 503 })
  return new Response(new Uint8Array([80, 75, 3, 4]), { status: 200 })
}
const blob = await api.exportDocx({ version: 1 }, 'modern')
assert.equal(blob.size, 4)
assert.equal(calls, 2)
assert.equal(lastBody.template, 'modern')

// Export errors carry the server message.
globalThis.fetch = async () => new Response(JSON.stringify({ error: { message: 'Document failed validation.' } }), {
  status: 400,
  headers: { 'Content-Type': 'application/json' },
})
await assert.rejects(() => api.exportDocx({ version: 9 }, 'classic'), /Document failed validation/)

console.log('JS api check passed')
