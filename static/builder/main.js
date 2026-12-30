import { fetchWithRetry } from '../http.js?v=9'
import { resetReviewDedupe, review as apiReview, roast as apiRoast, exportDocx } from './api.js?v=9'
import { renderEditor } from './editors.js?v=9'
import { parseToDocument } from './importers.js?v=9'
import { renderDocument } from './render.js?v=9'
import { preserveScroll, windowScrollTarget } from './scroll.js?v=9'
import { normalizeDocument } from './schema.js?v=9'
import { draftNameFromImport, validateUploadFile } from './upload.js?v=9'
import {
  INDEX_KEY, STORAGE_KEY, canRedo, canUndo, createDraft, createDraftFrom, deleteAllDrafts, deleteDraft,
  duplicateDraft, exportAllDrafts, getCurrentDraftId,
  getDocument, getRevision, importAllDrafts, isDirty, listDrafts, load, redo, renameDraft, replaceDocument,
  save, subscribe, switchDraft, undo, update,
} from './store.js?v=9'

const TEMPLATE_KEY = 'resume-builder-template-v1'

const editor = document.getElementById('editor')
const editorPane = document.getElementById('editor-pane')
const preview = document.getElementById('preview')
const reviewPanel = document.getElementById('review-panel')
const roastPanel = document.getElementById('roast-panel')
const roastBtn = document.getElementById('roastBtn')
const warning = document.getElementById('storage-warning')
const tabWarning = document.getElementById('tab-warning')
const jdInput = document.getElementById('job-description')
const draftSelect = document.getElementById('draft-select')
const templateSelect = document.getElementById('template-select')
const saveStatus = document.getElementById('save-status')
const uploadInput = document.getElementById('resume-upload')
const uploadPanel = document.getElementById('upload-panel')
const uploadBrowse = document.getElementById('upload-browse')
const uploadDropTitle = document.querySelector('.upload-drop-title')
const uploadError = document.getElementById('upload-error')
const uploadErrorMsg = document.getElementById('upload-error-msg')
const uploadRetry = document.getElementById('upload-retry')
const importBanner = document.getElementById('import-banner')
const importTitle = document.getElementById('import-title')
const importSummary = document.getElementById('import-summary')
const builderShell = document.getElementById('builder-shell')
const startScreen = document.getElementById('start-screen')
const workspace = document.getElementById('builder-workspace')
const continueDraftBtn = document.getElementById('continue-draft')
const continueDraftName = document.getElementById('continue-draft-name')

function el(tag, text, className) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = String(text)
  if (className) node.className = className
  return node
}

let previewQueued = false
let saveTimer = null
let reviewTimer = null
let highlight = new Set()
let roasting = false
let roastRequest = 0
let uploading = false
let lastUploadFile = null
let workspaceOpen = false

function showWarning(message) {
  warning.textContent = message
  warning.hidden = false
}

function refreshDraftControls() {
  if (draftSelect) {
    draftSelect.replaceChildren(...listDrafts().map(draft => {
      const option = el('option', draft.name)
      option.value = draft.id
      if (draft.current) option.selected = true
      return option
    }))
  }
  const undoBtn = document.querySelector('[data-action="undo"]')
  const redoBtn = document.querySelector('[data-action="redo"]')
  if (undoBtn) undoBtn.disabled = !canUndo()
  if (redoBtn) redoBtn.disabled = !canRedo()
}

function currentDraft() {
  return listDrafts().find(draft => draft.id === getCurrentDraftId()) || null
}

function clearReviewState() {
  highlight = new Set()
  reviewPanel.replaceChildren(el('p', 'Checks run automatically as you edit.', 'review-empty'))
  clearRoastState()
}

function clearRoastState() {
  roastRequest += 1
  if (roastPanel) {
    roastPanel.hidden = true
    roastPanel.replaceChildren()
  }
  if (roastBtn) roastBtn.setAttribute('aria-expanded', 'false')
}

function renderRoast(result) {
  roastPanel.hidden = false
  roastPanel.replaceChildren()
  const head = el('div', null, 'roast-head')
  head.append(el('h3', result.title || 'Roast report', 'roast-title'))
  head.append(el('span', `Heat ${result.heat}/100`, 'roast-badge'))
  roastPanel.append(head)
  if (result.verdict) roastPanel.append(el('p', result.verdict, 'roast-verdict'))
  const list = el('ol', null, 'roast-list')
  for (const burn of result.burns || []) {
    const item = el('li', null, 'roast-item')
    item.append(el('p', burn.roast, 'roast-line'))
    item.append(el('p', `Fix: ${burn.fix}`, 'roast-fix'))
    list.append(item)
  }
  roastPanel.append(list)
  if (roastBtn) roastBtn.setAttribute('aria-expanded', 'true')
}

function showRoastError(message) {
  roastPanel.hidden = false
  roastPanel.replaceChildren()
  const box = el('div', null, 'review-error')
  box.setAttribute('role', 'alert')
  box.append(el('span', `Roast failed: ${message}`))
  const retry = el('button', 'Try again', 'btn btn-inline')
  retry.type = 'button'
  retry.dataset.action = 'retry-roast'
  box.append(retry)
  roastPanel.append(box)
  if (roastBtn) roastBtn.setAttribute('aria-expanded', 'true')
}

async function runRoast() {
  if (roasting || !roastBtn) return
  roasting = true
  const myRequest = ++roastRequest
  const originalLabel = roastBtn.textContent
  roastBtn.disabled = true
  roastBtn.textContent = 'Roasting...'
  try {
    const result = await apiRoast(getDocument(), jdInput.value)
    if (myRequest !== roastRequest) return
    renderRoast(result)
  } catch (err) {
    if (myRequest !== roastRequest) return
    showRoastError(err?.message || 'Could not roast this resume.')
  } finally {
    roasting = false
    roastBtn.disabled = false
    roastBtn.textContent = originalLabel
  }
}

function showReviewError(message) {
  reviewPanel.replaceChildren()
  const box = el('div', null, 'review-error')
  box.setAttribute('role', 'alert')
  box.append(el('span', `Review unavailable: ${message}`))
  const retry = el('button', 'Retry review', 'btn btn-inline')
  retry.type = 'button'
  retry.dataset.action = 'retry-review'
  box.append(retry)
  reviewPanel.append(box)
}

function withStableScroll(fn) {
  return preserveScroll([editor, preview.parentElement, windowScrollTarget()], fn)
}

function metric(label, value, variant) {
  const box = el('div', null, variant ? `metric metric--${variant}` : 'metric')
  box.append(el('span', label), el('strong', value))
  return box
}

function renderReview(result) {
  reviewPanel.replaceChildren()
  const metrics = el('div', null, 'review-metrics')
  metrics.append(metric('Resume score', `${result.score} / 100`, 'score'))
  if (result.keywordMatch) {
    const match = result.keywordMatch
    metrics.append(metric('Keyword match', `${match.score}%`, match.score >= 70 ? 'good' : 'warn'))
    metrics.append(metric('Missing keywords', String(match.missing.length)))
    if (match.phrases?.missing?.length) {
      metrics.append(metric('Missing phrases', String(match.phrases.missing.length)))
    }
  }
  const warnings = result.issues.filter(issue => issue.severity === 'warn').length
  metrics.append(metric('To fix', String(warnings), warnings ? 'warn' : 'good'))
  reviewPanel.append(metrics)

  if (result.keywordMatch?.phrases?.missing?.length) {
    const missing = result.keywordMatch.phrases.missing.slice(0, 6).join(', ')
    reviewPanel.append(el('p', `Missing phrases: ${missing}`, 'review-empty'))
  }

  const missingSkills = [
    ...(result.keywordMatch?.missing || []),
    ...(result.keywordMatch?.phrases?.missing || []),
  ].slice(0, 12)
  if (missingSkills.length) {
    const row = el('div', null, 'missing-skills')
    row.append(el('span', 'Add missing:', 'review-empty'))
    for (const skill of missingSkills) {
      const btn = el('button', `+ ${skill}`, 'btn btn-inline skill-add')
      btn.type = 'button'
      btn.dataset.skill = skill
      row.append(btn)
    }
    reviewPanel.append(row)
  }

  if (!result.issues.length) {
    reviewPanel.append(el('p', 'No issues found. Give the draft a final read before exporting.', 'review-empty'))
    return
  }
  const list = el('ul', null, 'issue-list')
  for (const issue of result.issues) {
    const row = el('li', null, 'issue-row')
    const variant = issue.severity === 'warn' ? 'warn' : 'info'
    row.append(el('span', issue.severity === 'warn' ? 'Fix' : 'Tip', `issue-tag issue-tag--${variant}`))
    row.append(el('span', issue.message))
    list.append(row)
  }
  reviewPanel.append(list)
}

function getTemplate() {
  try {
    return localStorage.getItem(TEMPLATE_KEY) === 'modern' ? 'modern' : 'classic'
  } catch {
    return 'classic'
  }
}

function applyTemplate() {
  const template = getTemplate()
  preview.classList.toggle('template-modern', template === 'modern')
  if (templateSelect) templateSelect.value = template
}

function updatePageFit() {
  const warningEl = document.getElementById('page-fit-warning')
  if (!warningEl) return
  const width = preview.clientWidth
  // A4 printable area (210x297mm minus 18mm margins) is 1.5x taller than
  // wide; the on-screen paper uses the same proportion.
  warningEl.hidden = !(width > 0 && preview.scrollHeight > width * 1.5)
}

function paint(doc) {
  applyTemplate()
  renderDocument(doc, preview)
  for (const path of highlight) {
    const [section, id] = path.split('.')
    const node = preview.querySelector(`[data-entry-id="${CSS.escape(id)}"]`)
    if (node) node.classList.add('flash')
  }
  updatePageFit()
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
    if (!result.ok) {
      showWarning(result.message)
    } else if (saveStatus) {
      const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      saveStatus.textContent = `Saved locally · ${time}`
    }
  }, 400)
}

async function runReview() {
  try {
    const result = await apiReview(getDocument(), jdInput.value, getRevision())
    if (!result) return
    if (result.revision !== undefined && result.revision !== getRevision()) return
    highlight = new Set(result.issues.map(issue => issue.path))
    renderReview(result)
    queuePaint(getDocument())
  } catch (err) {
    showReviewError(err?.message || 'Could not run checks.')
  }
}

function scheduleReview() {
  clearTimeout(reviewTimer)
  reviewTimer = setTimeout(() => {
    runReview()
  }, 300)
}

editor.addEventListener('input', event => {
  const path = event.target.dataset.path
  if (!path) return
  update(path, event.target.value)
  if (roastPanel && !roastPanel.hidden) clearRoastState()
  queuePaint(getDocument())
  scheduleSave()
  scheduleReview()
})

editor.addEventListener('click', event => {
  const addKey = event.target.dataset.add
  const removePath = event.target.dataset.remove
  const addBulletPath = event.target.dataset.addBullet
  const addItemPath = event.target.dataset.addItem
  const removeBulletPath = event.target.dataset.removeBullet
  const removeItemPath = event.target.dataset.removeItem
  if (!addKey && !removePath && !addBulletPath && !addItemPath && !removeBulletPath && !removeItemPath) return
  const next = structuredClone(getDocument())
  let focusPath = null
  if (addKey) {
    const templates = {
      experience: { role: '', company: '', location: '', start: '', end: '', current: false, bullets: [''] },
      education: { degree: '', institution: '', location: '', year: '', gpa: '' },
      projects: { name: '', link: '', bullets: [''] },
      skills: { category: 'Languages', items: [''] },
      certifications: { name: '', issuer: '', year: '' },
    }
    next[addKey].push(templates[addKey])
  } else if (addBulletPath) {
    const [key, index] = addBulletPath.split('.')
    const entry = next[key][Number(index)]
    entry.bullets.push('')
    focusPath = `${key}.${index}.bullets.${entry.bullets.length - 1}`
  } else if (addItemPath) {
    const [key, index] = addItemPath.split('.')
    const entry = next[key][Number(index)]
    entry.items.push('')
    focusPath = `${key}.${index}.items.${entry.items.length - 1}`
  } else if (removeBulletPath) {
    const [key, index, bulletIndex] = removeBulletPath.split('.')
    const entry = next[key][Number(index)]
    entry.bullets.splice(Number(bulletIndex), 1)
    if (entry.bullets.length) {
      focusPath = `${key}.${index}.bullets.${Math.min(Number(bulletIndex), entry.bullets.length - 1)}`
    }
  } else if (removeItemPath) {
    const [key, index, itemIndex] = removeItemPath.split('.')
    const entry = next[key][Number(index)]
    entry.items.splice(Number(itemIndex), 1)
    if (entry.items.length) {
      focusPath = `${key}.${index}.items.${Math.min(Number(itemIndex), entry.items.length - 1)}`
    }
  } else {
    const [key, index] = removePath.split('.')
    next[key].splice(Number(index), 1)
  }
  replaceDocument(next)
  if (focusPath) {
    requestAnimationFrame(() => {
      document.querySelector(`#editor [data-path="${CSS.escape(focusPath)}"]`)?.focus()
    })
  }
})

jdInput.addEventListener('input', () => {
  if (roastPanel && !roastPanel.hidden) clearRoastState()
  scheduleReview()
})
if (roastBtn) roastBtn.addEventListener('click', runRoast)
if (roastPanel) {
  roastPanel.addEventListener('click', event => {
    if (event.target.dataset?.action === 'retry-roast') {
      event.preventDefault()
      runRoast()
    }
  })
}
reviewPanel.addEventListener('click', event => {
  if (event.target.dataset?.action === 'retry-review') {
    resetReviewDedupe()
    runReview()
    return
  }
  const skill = event.target.dataset?.skill
  if (!skill) return
  const next = structuredClone(getDocument())
  let entry = next.skills[0]
  if (!entry) {
    entry = { category: 'Skills', items: [] }
    next.skills.push(entry)
  }
  if (!entry.items.some(item => item.trim().toLowerCase() === skill.trim().toLowerCase())) {
    entry.items.push(skill)
  }
  replaceDocument(next)
})
subscribe((doc, meta) => {
  refreshDraftControls()
  updateUploadPanel(doc)
  if (meta.type === 'replace' || meta.type === 'structural') {
    withStableScroll(() => {
      renderEditor(doc, editor)
      clearReviewState()
      paint(doc)
    })
    scheduleReview()
    scheduleSave()
  }
})

document.querySelector('[data-action="new"]').addEventListener('click', () => {
  if (!confirm('Replace the current draft with a blank resume?')) return
  jdInput.value = ''
  importBanner.hidden = true
  openWorkspace()
  replaceDocument({ version: 1 }, { resetRevision: true })
})
document.querySelector('[data-action="undo"]').addEventListener('click', () => undo())
document.querySelector('[data-action="redo"]').addEventListener('click', () => redo())
editor.addEventListener('keydown', event => {
  const mod = event.ctrlKey || event.metaKey
  if (!mod) return
  const key = event.key.toLowerCase()
  const isUndo = key === 'z' && !event.shiftKey
  const isRedo = (key === 'z' && event.shiftKey) || key === 'y'
  if (!isUndo && !isRedo) return
  event.preventDefault()
  const path = document.activeElement?.dataset?.path
  if (isUndo ? undo() : redo()) {
    if (path) {
      requestAnimationFrame(() => {
        document.querySelector(`#editor [data-path="${CSS.escape(path)}"]`)?.focus()
      })
    }
  }
})
draftSelect.addEventListener('change', () => {
  if (switchDraft(draftSelect.value)) jdInput.value = ''
})
document.querySelector('[data-action="draft-new"]').addEventListener('click', () => {
  const name = prompt('Name for the new draft:', 'Untitled resume')
  if (name === null) return
  createDraft(name)
  jdInput.value = ''
})
document.querySelector('[data-action="draft-rename"]').addEventListener('click', () => {
  const current = currentDraft()
  if (!current) return
  const name = prompt('Rename draft:', current.name)
  if (name && name.trim()) renameDraft(current.id, name)
})
document.querySelector('[data-action="draft-delete"]').addEventListener('click', () => {
  const current = currentDraft()
  if (!current) return
  if (!confirm(`Delete draft "${current.name}"?`)) return
  deleteDraft(current.id)
  jdInput.value = ''
})
document.querySelector('[data-action="draft-duplicate"]').addEventListener('click', () => {
  duplicateDraft()
  jdInput.value = ''
})
document.querySelector('[data-action="draft-delete-all"]').addEventListener('click', () => {
  if (!confirm('Delete ALL local drafts? This cannot be undone.')) return
  deleteAllDrafts()
  jdInput.value = ''
})
document.querySelector('[data-action="backup-all"]').addEventListener('click', () => {
  const backup = exportAllDrafts()
  const blob = new Blob([JSON.stringify(backup, null, 2)], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = 'resume-builder-backup.json'
  a.click()
  URL.revokeObjectURL(a.href)
})

const SAMPLE_DOC = {
  version: 1,
  contact: {
    name: 'Ananya Sharma', title: 'Senior Data Scientist', email: 'ananya.sharma@example.com',
    phone: '+1-555-312-8842', location: 'Bengaluru, India',
    linkedin: 'https://linkedin.com/in/ananya-sharma-21', github: 'https://github.com/ananyasharma', website: '',
  },
  summary: 'Machine learning and NLP engineer with 5+ years building predictive models and text extraction pipelines using Python, scikit-learn, NLTK, and spaCy.',
  experience: [{
    role: 'Data Scientist', company: 'NovaFin Analytics', location: '', start: '2022', end: '', current: true,
    bullets: ['Trained multi-class document classifiers using scikit-learn.', 'Built spaCy NER pipelines deployed via Flask.'],
  }],
  education: [{
    degree: 'M.S. in Data Science', institution: 'Indian Institute of Technology Delhi',
    location: '', year: '2020', gpa: '3.88/4.0',
  }],
  projects: [{
    name: 'Resume Classifier', link: 'https://github.com/ananyasharma',
    bullets: ['Built an NLP resume classification service.'],
  }],
  skills: [
    { category: 'Languages', items: ['Python', 'SQL'] },
    { category: 'ML & NLP', items: ['scikit-learn', 'spaCy', 'NLTK'] },
  ],
  certifications: [{
    name: 'AWS Certified Cloud Practitioner', issuer: 'Amazon', year: '2023',
  }],
}
function loadSample() {
  if (hasDraftContent(getDocument()) && !confirm('Replace the current draft with the sample resume?')) return
  jdInput.value = ''
  clearUploadError()
  importBanner.hidden = true
  openWorkspace()
  replaceDocument(structuredClone(SAMPLE_DOC), { resetRevision: true })
}
for (const button of document.querySelectorAll('[data-action="sample"]')) {
  button.addEventListener('click', loadSample)
}

document.querySelector('[data-action="start-scratch"]')?.addEventListener('click', () => {
  importBanner.hidden = true
  clearUploadError()
  if (hasDraftContent(getDocument())) createDraft('Untitled resume')
  openWorkspace()
  focusEditor()
})

document.querySelector('[data-action="continue-draft"]')?.addEventListener('click', () => {
  clearUploadError()
  importBanner.hidden = true
  openWorkspace()
  focusEditor()
})

templateSelect.addEventListener('change', () => {
  try { localStorage.setItem(TEMPLATE_KEY, templateSelect.value) } catch { /* ignore */ }
  paint(getDocument())
})
document.querySelector('[data-action="print"]').addEventListener('click', () => window.print())
const docxButton = document.querySelector('[data-action="docx"]')
let exporting = false
docxButton.addEventListener('click', async () => {
  if (exporting) return
  exporting = true
  const originalLabel = docxButton.textContent
  docxButton.disabled = true
  docxButton.textContent = 'Preparing DOCX...'
  try {
    const blob = await exportDocx(getDocument(), getTemplate())
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${(getDocument().contact.name || 'Resume').replace(/[^A-Za-z0-9 _-]/g, '') || 'Resume'}.docx`
    a.click()
    URL.revokeObjectURL(a.href)
  } catch (err) {
    showWarning(`DOCX export failed: ${err.message}`)
  } finally {
    exporting = false
    docxButton.disabled = false
    docxButton.textContent = originalLabel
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
function hasDraftContent(doc) {
  if (Object.values(doc.contact || {}).some(value => String(value || '').trim())) return true
  if (String(doc.summary || '').trim()) return true
  if (doc.experience?.length || doc.education?.length || doc.projects?.length || doc.certifications?.length) return true
  return (doc.skills || []).some(entry => (entry.items || []).some(item => String(item || '').trim()))
}

function showImportChecks(doc) {
  const checks = []
  if (!doc.contact.email.trim()) checks.push('no email found')
  if (!doc.contact.phone.trim()) checks.push('no phone found')
  if (!doc.contact.location.trim()) checks.push('no location found')
  if (!doc.experience.length && doc.projects.length) checks.push('no experience entries — projects were imported instead')
  if (doc.projects.some(project => !(project.bullets || []).length)) checks.push('some projects have no bullets')
  if (!doc.education.length) checks.push('no education entries found')
  if (checks.length) {
    showWarning(`Imported draft — please review: ${checks.join(' · ')}.`)
  }
}

function showImportBanner(name, doc, { createdNewDraft = false } = {}) {
  if (!importBanner) return
  const skillCount = (doc.skills || []).reduce(
    (total, entry) => total + (entry.items || []).filter(item => String(item).trim()).length,
    0,
  )
  const roles = (doc.experience || []).length
  const degrees = (doc.education || []).length
  importTitle.textContent = name && name !== 'Untitled resume' ? `${name} imported` : 'Resume imported'
  const parts = [
    `${skillCount} skill${skillCount === 1 ? '' : 's'}`,
    `${roles} role${roles === 1 ? '' : 's'}`,
    `${degrees} degree${degrees === 1 ? '' : 's'}`,
  ]
  if (createdNewDraft) parts.push('saved as a new draft')
  importSummary.textContent = `${parts.join(', ')}.`
  importBanner.hidden = false
  updateView()
}

function focusEditor() {
  const target = editor.querySelector('[data-path="contact.name"]')
    || editor.querySelector('input, textarea, button')
  if (target) {
    target.focus()
    target.scrollIntoView({ block: 'center', behavior: 'smooth' })
  }
  editorPane?.scrollIntoView({ block: 'start', behavior: 'smooth' })
}

function showUploadError(message, { retry = false } = {}) {
  if (!uploadError || !uploadErrorMsg) return
  uploadErrorMsg.textContent = message
  uploadError.hidden = false
  if (uploadRetry) uploadRetry.hidden = !retry
}

function clearUploadError() {
  if (uploadError) uploadError.hidden = true
  if (uploadErrorMsg) uploadErrorMsg.textContent = ''
  if (uploadRetry) uploadRetry.hidden = true
}

function openWorkspace() {
  workspaceOpen = true
  updateView()
}

function updateView() {
  const bannerVisible = Boolean(importBanner && !importBanner.hidden)
  if (startScreen) startScreen.hidden = workspaceOpen || bannerVisible
  if (workspace) workspace.hidden = !workspaceOpen
  builderShell?.classList.toggle('workspace-open', workspaceOpen)
  if (continueDraftBtn) {
    const hasContent = hasDraftContent(getDocument())
    continueDraftBtn.hidden = workspaceOpen || bannerVisible || !hasContent
    if (continueDraftName) {
      continueDraftName.textContent = currentDraft()?.name || 'current draft'
    }
  }
}

function updateUploadPanel() {
  updateView()
}

function importParsedPayload(payload, { filename = '' } = {}) {
  const imported = parseToDocument(payload)
  const name = draftNameFromImport(imported, filename || payload?.filename || '')
  const createdNewDraft = hasDraftContent(getDocument())
  if (createdNewDraft) {
    createDraftFrom(imported, name)
  } else {
    replaceDocument(imported, { resetRevision: true, recordHistory: false })
    const current = currentDraft()
    if (current && current.name === 'Untitled resume' && name && name !== 'Untitled resume') {
      renameDraft(current.id, name)
    }
  }
  jdInput.value = ''
  clearUploadError()
  showImportChecks(getDocument())
  showImportBanner(name, getDocument(), { createdNewDraft })
  updateUploadPanel()
  return true
}

async function uploadResumeFile(file) {
  if (!file || uploading) return
  lastUploadFile = file
  clearUploadError()
  const problem = validateUploadFile(file)
  if (problem) {
    showUploadError(problem, { retry: false })
    return
  }
  uploading = true
  const originalTitle = uploadDropTitle?.textContent
  const originalStatus = saveStatus?.textContent
  if (uploadDropTitle) uploadDropTitle.textContent = 'Reading your resume...'
  if (saveStatus) saveStatus.textContent = 'Reading resume...'
  if (uploadInput) uploadInput.disabled = true
  if (uploadBrowse) uploadBrowse.disabled = true
  try {
    const form = new FormData()
    form.append('file', file)
    const res = await fetchWithRetry('/api/parse', { method: 'POST', body: form }, {
      retries: 2,
      baseDelay: 400,
      timeoutMs: 30000,
    })
    const payload = await res.json().catch(() => ({}))
    importParsedPayload(payload, { filename: file.name })
    importBanner?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  } catch (err) {
    showUploadError(err?.message || 'Could not read that resume. Please try again.', {
      retry: Boolean(err?.retryable),
    })
  } finally {
    uploading = false
    if (uploadDropTitle) {
      uploadDropTitle.textContent = originalTitle || 'Upload resume'
    }
    if (uploadInput) uploadInput.disabled = false
    if (uploadBrowse) uploadBrowse.disabled = false
    if (saveStatus && saveStatus.textContent === 'Reading resume...') {
      saveStatus.textContent = originalStatus || 'Saved locally as you type'
    }
  }
}

async function runRoastFromImport() {
  const dock = document.getElementById('review-dock')
  if (dock) dock.scrollIntoView({ behavior: 'smooth', block: 'start' })
  await runRoast()
  if (roastPanel && !roastPanel.hidden) {
    roastPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }
}

if (importBanner) {
  importBanner.addEventListener('click', event => {
    const action = event.target.closest?.('[data-action]')?.dataset.action
    if (action === 'edit-import') {
      event.preventDefault()
      openWorkspace()
      focusEditor()
    } else if (action === 'roast-import') {
      event.preventDefault()
      openWorkspace()
      runRoastFromImport()
    }
  })
}

if (uploadInput) {
  uploadInput.addEventListener('change', event => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (file) uploadResumeFile(file)
  })
}
if (uploadBrowse && uploadInput) {
  uploadBrowse.addEventListener('click', () => uploadInput.click())
}
if (uploadRetry) {
  uploadRetry.addEventListener('click', () => {
    if (lastUploadFile) uploadResumeFile(lastUploadFile)
  })
}
if (uploadPanel) {
  for (const type of ['dragenter', 'dragover']) {
    uploadPanel.addEventListener(type, event => {
      event.preventDefault()
      uploadPanel.classList.add('dragover')
    })
  }
  for (const type of ['dragleave', 'drop']) {
    uploadPanel.addEventListener(type, event => {
      event.preventDefault()
      uploadPanel.classList.remove('dragover')
    })
  }
  uploadPanel.addEventListener('drop', event => {
    const file = event.dataTransfer?.files?.[0]
    if (file) uploadResumeFile(file)
  })
}
document.getElementById('load-json').addEventListener('change', async event => {
  const file = event.target.files?.[0]
  if (!file) return
  try {
    const parsed = JSON.parse(await file.text())
    jdInput.value = ''
    if (Array.isArray(parsed?.drafts)) {
      const restored = importAllDrafts(parsed)
      if (!restored) throw new Error('No valid drafts found in backup file.')
      showWarning(`Restored ${restored} draft${restored === 1 ? '' : 's'} from backup.`)
      return
    }
    const doc = normalizeDocument(parsed)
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
  withStableScroll(() => {
    clearReviewState()
    renderEditor(getDocument(), editor)
    paint(getDocument())
  })
  refreshDraftControls()
  tabWarning.hidden = true
  scheduleReview()
})
window.addEventListener('storage', event => {
  const isDraftKey = event.key === STORAGE_KEY
    || event.key === INDEX_KEY
    || event.key?.startsWith('resume-builder-draft-')
  if (!isDraftKey || !event.newValue) return
  if (isDirty()) {
    tabWarning.hidden = false
    return
  }
  const result = load()
  if (!result.ok) showWarning(result.message)
  withStableScroll(() => {
    renderEditor(getDocument(), editor)
    clearReviewState()
    paint(getDocument())
  })
  refreshDraftControls()
  tabWarning.hidden = true
  scheduleReview()
})

const loaded = load()
clearReviewState()
renderEditor(getDocument(), editor)
paint(getDocument())
refreshDraftControls()
updateView()
if (loaded.loaded) {
  runReview()
} else {
  scheduleReview()
}
if (!loaded.ok) showWarning(loaded.message)
