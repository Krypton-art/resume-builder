let controller = null
let lastKey = null

export async function review(document, jd, revision) {
  const key = JSON.stringify({ document, jd })
  if (key === lastKey) return null
  if (controller) controller.abort()
  controller = new AbortController()
  try {
    const res = await fetch('/api/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document, jobDescription: jd, revision }),
      signal: controller.signal,
    })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(data.error?.message || `Review failed (${res.status})`)
    lastKey = key
    return data
  } catch (err) {
    lastKey = null
    if (err.name === 'AbortError') return null
    throw err
  }
}

export async function exportDocx(document, template = 'classic') {
  const res = await fetch('/api/export/docx', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document, template }),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.error?.message || `Export failed (${res.status})`)
  }
  return res.blob()
}
