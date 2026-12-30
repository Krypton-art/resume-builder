import { fetchWithRetry } from '../http.js?v=6'

const RETRY = { retries: 2, baseDelay: 300 }
const EXPORT_RETRY = { retries: 1, baseDelay: 300 }

let controller = null
let lastKey = null
let sequence = 0

export function resetReviewDedupe() {
  lastKey = null
}

export async function review(document, jd, revision) {
  const key = JSON.stringify({ document, jd })
  if (key === lastKey) return null
  if (controller) controller.abort()
  controller = new AbortController()
  const current = controller
  const mySequence = ++sequence
  try {
    const res = await fetchWithRetry('/api/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document, jobDescription: jd, revision }),
      signal: current.signal,
    }, RETRY)
    const data = await res.json().catch(() => ({}))
    if (mySequence !== sequence) return null
    lastKey = key
    return data
  } catch (err) {
    if (err?.name === 'AbortError') return null
    if (mySequence === sequence) lastKey = null
    throw err
  }
}

export async function roast(document, jd = '') {
  const res = await fetchWithRetry('/api/roast', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document, jobDescription: jd }),
  }, { retries: 1, baseDelay: 300 })
  return res.json()
}

export async function exportDocx(document, template = 'classic') {
  const res = await fetchWithRetry('/api/export/docx', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document, template }),
  }, EXPORT_RETRY)
  return res.blob()
}
