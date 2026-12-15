import { review as apiReview, exportDocx } from './api.js'
import { renderEditor } from './editors.js'
import { parseToDocument } from './importers.js'
import { renderDocument } from './render.js'
import { normalizeDocument } from './schema.js'
import {
  STORAGE_KEY, getDocument, getRevision, isDirty, load, replaceDocument, save, subscribe, update,
} from './store.js'

const editor = document.getElementById('editor')
const preview = document.getElementById('preview')
const reviewPanel = document.getElementById('review-panel')
const warning = document.getElementById('storage-warning')
const tabWarning = document.getElementById('tab-warning')
const jdInput = document.createElement('textarea')
jdInput.placeholder = 'Job description (optional)'
jdInput.rows = 3
jdInput.style.width = '100%'
reviewPanel.before(jdInput)

let previewQueued = false
let saveTimer = null
let reviewTimer = null
let highlight = new Set()

function showWarning(message) {
  warning.textContent = message
  warning.hidden = false
}

function clearReviewState() {
  highlight = new Set()
  reviewPanel.replaceChildren()
}

function paint(doc) {
  renderDocument(doc, preview)
  for (const path of highlight) {
    const [section, id] = path.split('.')
    const node = preview.querySelector(`[data-entry-id="${CSS.escape(id)}"]`)
    if (node) node.classList.add('flash')
  }
}

function queuePaint(doc) {
  if (previewQueued) return
  previewQueued = true
  requestAnimationFrame(() => {
    previewQueued = false
    paint(doc)
  })
}

function scheduleSave() {
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => {
    const result = save()
    if (!result.ok) showWarning(result.message)
  }, 400)
}

async function runReview() {
  const result = await apiReview(getDocument(), jdInput.value, getRevision())
  if (!result) return
  if (result.revision !== undefined && result.revision !== getRevision()) return
  highlight = new Set(result.issues.map(issue => issue.path))
  reviewPanel.replaceChildren()
  const score = document.createElement('div')
  score.className = 'score'
  score.textContent = `Resume score: ${result.score}/100`
  reviewPanel.append(score)
  for (const issue of result.issues) {
    const row = document.createElement('div')
    row.className = 'issue'
    row.textContent = `${issue.severity}: ${issue.message}`
    reviewPanel.append(row)
  }
  queuePaint(getDocument())
}

function scheduleReview() {
  clearTimeout(reviewTimer)
  reviewTimer = setTimeout(() => {
    runReview().catch(err => showWarning(err.message))
  }, 300)
}

editor.addEventListener('input', event => {
  const path = event.target.dataset.path
  if (!path) return
  update(path, event.target.value)
  queuePaint(getDocument())
  scheduleSave()
  scheduleReview()
})

editor.addEventListener('click', event => {
  const addKey = event.target.dataset.add
  const removePath = event.target.dataset.remove
  if (!addKey && !removePath) return
  const next = structuredClone(getDocument())
  if (addKey) {
    const templates = {
      experience: { role: '', company: '', location: '', start: '', end: '', current: false, bullets: [''] },
      education: { degree: '', institution: '', location: '', year: '', gpa: '' },
      projects: { name: '', link: '', bullets: [''] },
      skills: { category: 'Languages', items: [''] },
      certifications: { name: '', issuer: '', year: '' },
    }
    next[addKey].push(templates[addKey])
  } else {
    const [key, index] = removePath.split('.')
    next[key].splice(Number(index), 1)
  }
  replaceDocument(next)
})

jdInput.addEventListener('input', scheduleReview)
subscribe((doc, meta) => {
  if (meta.type === 'replace' || meta.type === 'structural') {
    renderEditor(doc, editor)
    clearReviewState()
    paint(doc)
    scheduleReview()
    scheduleSave()
  }
})

document.querySelector('[data-action="new"]').addEventListener('click', () => {
  if (!confirm('Replace the current draft with a blank resume?')) return
  jdInput.value = ''
  replaceDocument({ version: 1 }, { resetRevision: true })
})
document.querySelector('[data-action="print"]').addEventListener('click', () => window.print())
document.querySelector('[data-action="docx"]').addEventListener('click', async () => {
  try {
    const blob = await exportDocx(getDocument())
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${(getDocument().contact.name || 'Resume').replace(/[^A-Za-z0-9 _-]/g, '') || 'Resume'}.docx`
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (err) {
    showWarning(err.message)
  }
})
document.querySelector('[data-action="download"]').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(getDocument(), null, 2)], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = 'resume-draft.json'
  a.click()
  URL.revokeObjectURL(a.href)
})
document.getElementById('import-parsed').addEventListener('change', async event => {
  const file = event.target.files?.[0]
  if (!file) return
  const form = new FormData()
  form.append('file', file)
  try {
    const res = await fetch('/api/parse', { method: 'POST', body: form })
    const payload = await res.json()
    if (!res.ok) throw new Error(payload.error || `Import failed (${res.status})`)
    const imported = parseToDocument(payload)
    const label = `${imported.skills.reduce((n, s) => n + s.items.length, 0)} skills, ${imported.experience.length} roles, ${imported.education.length} degrees found. Replace draft?`
    if (confirm(label)) {
      jdInput.value = ''
      replaceDocument(imported, { resetRevision: true })
    }
  } catch (err) {
    showWarning(`Import failed: ${err.message}`)
  }
})
document.getElementById('load-json').addEventListener('change', async event => {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    const doc = normalizeDocument(JSON.parse(await file.text()))
    jdInput.value = ''
    replaceDocument(doc, { resetRevision: true })
  } catch (err) {
    showWarning(`Could not load JSON: ${err.message}`)
  }
})
document.querySelector('[data-action="keep-mine"]').addEventListener('click', () => {
  tabWarning.hidden = true
})
document.querySelector('[data-action="reload-tab"]').addEventListener('click', () => {
  const result = load()
  if (!result.ok) showWarning(result.message)
  jdInput.value = ''
  clearReviewState()
  renderEditor(getDocument(), editor)
  paint(getDocument())
  tabWarning.hidden = true
  scheduleReview()
})
window.addEventListener('storage', event => {
  if (event.key !== STORAGE_KEY || !event.newValue) return
  if (isDirty()) {
    tabWarning.hidden = false
    return
  }
  const result = load()
  if (!result.ok) showWarning(result.message)
  renderEditor(getDocument(), editor)
  clearReviewState()
  paint(getDocument())
  tabWarning.hidden = true
  scheduleReview()
})

const loaded = load()
renderEditor(getDocument(), editor)
paint(getDocument())
if (loaded.loaded) {
  runReview().catch(() => {})
} else {
  scheduleReview()
}
if (!loaded.ok) showWarning(loaded.message)
