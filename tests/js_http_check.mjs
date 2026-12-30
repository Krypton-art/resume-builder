import assert from 'node:assert/strict'
import { fetchWithRetry, HttpError, isRetryableStatus } from '../static/http.js'

const noSleep = async () => {}

// Retries retryable statuses and then succeeds.
let calls = 0
const flaky = async () => {
  calls += 1
  if (calls < 3) {
    return new Response(JSON.stringify({ error: { message: 'busy' } }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' },
    })
  }
  return new Response(JSON.stringify({ ok: true }), { status: 200 })
}
const okRes = await fetchWithRetry('/api/review', { method: 'POST' }, { fetchImpl: flaky, sleep: noSleep, retries: 2 })
assert.equal(okRes.status, 200)
assert.equal(calls, 3)

// Does not retry non-retryable client errors.
calls = 0
let failed = null
try {
  await fetchWithRetry('/x', {}, {
    fetchImpl: async () => {
      calls += 1
      return new Response(JSON.stringify({ error: { message: 'bad', code: 'invalid' } }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' },
      })
    },
    sleep: noSleep,
  })
} catch (err) {
  failed = err
}
assert.ok(failed instanceof HttpError)
assert.equal(failed.status, 400)
assert.equal(failed.retryable, false)
assert.equal(failed.message, 'bad')
assert.equal(failed.code, 'invalid')
assert.equal(calls, 1)

// Retries network failures and surfaces a retryable HttpError.
calls = 0
failed = null
try {
  await fetchWithRetry('/x', {}, {
    fetchImpl: async () => {
      calls += 1
      throw new TypeError('Failed to fetch')
    },
    sleep: noSleep,
    retries: 2,
  })
} catch (err) {
  failed = err
}
assert.equal(calls, 3)
assert.ok(failed instanceof HttpError)
assert.equal(failed.retryable, true)

// Aborted requests are never retried.
calls = 0
const ctrl = new AbortController()
ctrl.abort()
failed = null
try {
  await fetchWithRetry('/x', { signal: ctrl.signal }, {
    fetchImpl: async () => {
      calls += 1
      throw Object.assign(new Error('aborted'), { name: 'AbortError' })
    },
    sleep: noSleep,
  })
} catch (err) {
  failed = err
}
assert.equal(failed.name, 'AbortError')
assert.equal(calls, 0)

// Backoff delays grow exponentially.
const delays = []
failed = null
try {
  await fetchWithRetry('/x', {}, {
    retries: 2,
    baseDelay: 100,
    sleep: async ms => delays.push(ms),
    fetchImpl: async () => new Response('{}', { status: 502 }),
  })
} catch (err) {
  failed = err
}
assert.deepEqual(delays, [100, 200])
assert.equal(failed.status, 502)
assert.equal(isRetryableStatus(429), true)
assert.equal(isRetryableStatus(404), false)

// Hanging requests time out, abort, retry, and report a timeout code.
calls = 0
const hangingFetch = (url, opts) => new Promise((resolve, reject) => {
  calls += 1
  opts.signal.addEventListener('abort', () => {
    reject(Object.assign(new Error('aborted'), { name: 'AbortError' }))
  })
})
failed = null
try {
  await fetchWithRetry('/x', {}, { fetchImpl: hangingFetch, sleep: noSleep, retries: 1, timeoutMs: 5 })
} catch (err) {
  failed = err
}
assert.equal(calls, 2)
assert.equal(failed.code, 'timeout')
assert.equal(failed.retryable, true)

console.log('JS http check passed')
