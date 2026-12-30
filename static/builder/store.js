import { editorUrlValue, normalizeDocument, normalizeEditorDocument } from './schema.js?v=6'

const KEY = 'resume-builder-document-v1'
const INDEX_KEY = 'resume-builder-drafts-index-v1'
const DRAFT_PREFIX = 'resume-builder-draft-'
const HISTORY_PREFIX = 'resume-builder-history-'
const HISTORY_LIMIT = 50
const COALESCE_MS = 1000

let doc = normalizeDocument({ version: 1 })
let revision = 0
let dirty = false
const listeners = new Set()

let index = null // { currentId, drafts: [{ id, name, customName, updatedAt }] }
let past = []
let future = []
let lastEdit = { path: null, at: 0 }

export function getDocument() { return doc }
export function getRevision() { return revision }
export function isDirty() { return dirty }

export function subscribe(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

function notify(meta = {}) {
  for (const fn of listeners) fn(doc, meta)
}

function draftKey(id) {
  return `${DRAFT_PREFIX}${id}-v1`
}

function newDraftId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `d-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function readIndex() {
  try {
    const raw = localStorage.getItem(INDEX_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (!parsed || !Array.isArray(parsed.drafts) || !parsed.drafts.length) return null
    if (!parsed.drafts.some(d => d.id === parsed.currentId)) {
      parsed.currentId = parsed.drafts[0].id
    }
    return parsed
  } catch {
    return null
  }
}

function writeIndex() {
  localStorage.setItem(INDEX_KEY, JSON.stringify(index))
}

function currentMeta() {
  return index?.drafts.find(d => d.id === index.currentId) || null
}

function deriveName() {
  return String(doc.contact?.name || '').trim() || 'Untitled resume'
}

function ensureIndex(loadedDoc = null) {
  if (index) return index
  index = readIndex()
  if (index) return index
  const name = String(loadedDoc?.contact?.name || '').trim() || 'Untitled resume'
  index = {
    currentId: 'default',
    drafts: [{ id: 'default', name, customName: false, updatedAt: loadedDoc ? Date.now() : 0 }],
  }
  return index
}

function clearHistory() {
  past = []
  future = []
  lastEdit = { path: null, at: 0 }
}

function historyKey(id) {
  return `${HISTORY_PREFIX}${id}-v1`
}

function persistHistory() {
  try {
    if (!index?.currentId) return
    sessionStorage.setItem(historyKey(index.currentId), JSON.stringify({ past, future }))
  } catch { /* session storage may be unavailable */ }
}

function restoreHistory() {
  past = []
  future = []
  lastEdit = { path: null, at: 0 }
  try {
    if (!index?.currentId) return
    const raw = sessionStorage.getItem(historyKey(index.currentId))
    if (!raw) return
    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed?.past)) past = parsed.past.slice(-HISTORY_LIMIT)
    if (Array.isArray(parsed?.future)) future = parsed.future.slice(-HISTORY_LIMIT)
  } catch { /* ignore corrupt history */ }
}

function pushHistory(pathKey = null) {
  const now = Date.now()
  if (pathKey && lastEdit.path === pathKey && now - lastEdit.at < COALESCE_MS) {
    lastEdit.at = now
    return
  }
  past.push(structuredClone(doc))
  if (past.length > HISTORY_LIMIT) past.shift()
  future = []
  lastEdit = { path: pathKey, at: now }
  persistHistory()
}

function applySnapshot(snapshot) {
  doc = structuredClone(snapshot)
  revision += 1
  dirty = true
  lastEdit = { path: null, at: 0 }
  notify({ type: 'replace' })
}

export function canUndo() { return past.length > 0 }
export function canRedo() { return future.length > 0 }

export function undo() {
  if (!past.length) return false
  future.push(structuredClone(doc))
  applySnapshot(past.pop())
  persistHistory()
  return true
}

export function redo() {
  if (!future.length) return false
  past.push(structuredClone(doc))
  applySnapshot(future.pop())
  persistHistory()
  return true
}

export function update(path, value, { structural = false } = {}) {
  pushHistory(path)
  const next = structuredClone(doc)
  const parts = path.split('.')
  let target = next
  for (const part of parts.slice(0, -1)) target = target[part]
  const field = parts.at(-1)
  const urlFields = new Set(['linkedin', 'github', 'website', 'link'])
  target[field] = urlFields.has(field) ? editorUrlValue(value) : value
  doc = normalizeEditorDocument(next)
  revision += 1
  dirty = true
  notify({ type: structural ? 'structural' : 'input', path })
}

export function replaceDocument(next, { silent = false, resetRevision = false, markDirty = true, recordHistory = true } = {}) {
  if (recordHistory && !silent) pushHistory(null)
  doc = normalizeDocument(next)
  revision = resetRevision ? 0 : revision + 1
  dirty = markDirty
  if (!silent) notify({ type: 'replace' })
}

export function listDrafts() {
  ensureIndex()
  return index.drafts.map(d => ({
    id: d.id,
    name: d.id === index.currentId && !d.customName ? deriveName() : (d.name || 'Untitled resume'),
    updatedAt: d.updatedAt || 0,
    current: d.id === index.currentId,
  }))
}

export function getCurrentDraftId() {
  ensureIndex()
  return index.currentId
}

export function createDraft(name = '') {
  save()
  ensureIndex()
  const clean = String(name || '').trim()
  const id = newDraftId()
  index.drafts.push({ id, name: clean || 'Untitled resume', customName: Boolean(clean), updatedAt: Date.now() })
  index.currentId = id
  doc = normalizeDocument({ version: 1 })
  clearHistory()
  revision += 1
  dirty = false
  try {
    const blob = JSON.stringify(doc)
    localStorage.setItem(draftKey(id), blob)
    localStorage.setItem(KEY, blob)
    writeIndex()
  } catch { /* in-memory state still switches; a later save reports storage errors */ }
  notify({ type: 'replace' })
  return id
}

export function createDraftFrom(nextDocument, name = '') {
  ensureIndex()
  save()
  const normalized = normalizeDocument(nextDocument)
  const clean = String(name || '').trim()
    || String(normalized.contact?.name || '').trim()
    || 'Imported resume'
  const id = newDraftId()
  index.drafts.push({ id, name: clean, customName: true, updatedAt: Date.now() })
  index.currentId = id
  doc = normalized
  clearHistory()
  revision += 1
  dirty = false
  try {
    const blob = JSON.stringify(doc)
    localStorage.setItem(draftKey(id), blob)
    localStorage.setItem(KEY, blob)
    writeIndex()
  } catch { /* in-memory state still switches; a later save reports storage errors */ }
  notify({ type: 'replace' })
  return id
}

export function switchDraft(id) {
  ensureIndex()
  if (id === index.currentId || !index.drafts.some(d => d.id === id)) return false
  save()
  const raw = localStorage.getItem(draftKey(id))
  try {
    doc = raw ? normalizeDocument(JSON.parse(raw)) : normalizeDocument({ version: 1 })
  } catch {
    return false
  }
  index.currentId = id
  restoreHistory()
  revision += 1
  dirty = false
  try { writeIndex() } catch { /* ignore */ }
  notify({ type: 'replace' })
  return true
}

export function renameDraft(id, name) {
  ensureIndex()
  const meta = index.drafts.find(d => d.id === id)
  const clean = String(name || '').trim()
  if (!meta || !clean) return false
  meta.name = clean
  meta.customName = true
  meta.updatedAt = Date.now()
  try { writeIndex() } catch { /* ignore */ }
  notify({ type: 'drafts' })
  return true
}

export function deleteDraft(id) {
  ensureIndex()
  const position = index.drafts.findIndex(d => d.id === id)
  if (position < 0) return false
  const wasCurrent = id === index.currentId
  try { localStorage.removeItem(draftKey(id)) } catch { /* ignore */ }
  index.drafts.splice(position, 1)

  if (!index.drafts.length) {
    const freshId = newDraftId()
    index.drafts.push({ id: freshId, name: 'Untitled resume', customName: false, updatedAt: Date.now() })
    index.currentId = freshId
    doc = normalizeDocument({ version: 1 })
    clearHistory()
    dirty = false
    try {
      const blob = JSON.stringify(doc)
      localStorage.setItem(draftKey(freshId), blob)
      localStorage.setItem(KEY, blob)
      writeIndex()
    } catch { /* ignore */ }
    notify({ type: 'replace' })
    return true
  }

  if (wasCurrent) {
    index.currentId = index.drafts[0].id
    const raw = localStorage.getItem(draftKey(index.currentId))
    try {
      doc = raw ? normalizeDocument(JSON.parse(raw)) : normalizeDocument({ version: 1 })
    } catch {
      doc = normalizeDocument({ version: 1 })
    }
    restoreHistory()
    dirty = false
  }
  try { writeIndex() } catch { /* ignore */ }
  notify({ type: wasCurrent ? 'replace' : 'drafts' })
  return true
}

export function duplicateDraft(id) {
  ensureIndex()
  const sourceId = id || index.currentId
  const sourceMeta = index.drafts.find(d => d.id === sourceId)
  if (!sourceMeta) return null
  save()
  let sourceDoc
  if (sourceId === index.currentId) {
    sourceDoc = structuredClone(doc)
  } else {
    const raw = localStorage.getItem(draftKey(sourceId))
    if (!raw) return null
    try {
      sourceDoc = normalizeDocument(JSON.parse(raw))
    } catch {
      return null
    }
  }
  const baseName = sourceMeta.name || 'Untitled resume'
  let copyName = `${baseName} copy`
  let suffix = 2
  while (index.drafts.some(d => d.name === copyName)) {
    copyName = `${baseName} copy ${suffix}`
    suffix += 1
  }
  const newId = newDraftId()
  index.drafts.push({ id: newId, name: copyName, customName: true, updatedAt: Date.now() })
  index.currentId = newId
  doc = normalizeDocument(sourceDoc)
  clearHistory()
  revision += 1
  dirty = false
  try {
    const blob = JSON.stringify(doc)
    localStorage.setItem(draftKey(newId), blob)
    localStorage.setItem(KEY, blob)
    writeIndex()
  } catch { /* in-memory state still switches; a later save reports storage errors */ }
  notify({ type: 'replace' })
  return newId
}

export function exportAllDrafts() {
  ensureIndex()
  save()
  return {
    version: 1,
    exportedAt: new Date().toISOString(),
    currentId: index.currentId,
    drafts: index.drafts.map(meta => {
      let document = null
      if (meta.id === index.currentId) {
        document = structuredClone(doc)
      } else {
        try {
          const raw = localStorage.getItem(draftKey(meta.id))
          document = raw ? JSON.parse(raw) : null
        } catch {
          document = null
        }
      }
      return {
        id: meta.id,
        name: meta.name || 'Untitled resume',
        customName: Boolean(meta.customName),
        updatedAt: meta.updatedAt || 0,
        document,
      }
    }),
  }
}

export function deleteAllDrafts() {
  ensureIndex()
  for (const meta of index.drafts) {
    try { localStorage.removeItem(draftKey(meta.id)) } catch { /* ignore */ }
  }
  try {
    localStorage.removeItem(KEY)
    localStorage.removeItem(INDEX_KEY)
  } catch { /* ignore */ }
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith(HISTORY_PREFIX)) sessionStorage.removeItem(key)
    }
  } catch { /* ignore */ }
  index = null
  doc = normalizeDocument({ version: 1 })
  clearHistory()
  revision += 1
  dirty = false
  ensureIndex()
  save()
  notify({ type: 'replace' })
  return true
}

export function importAllDrafts(backup) {
  const entries = Array.isArray(backup?.drafts) ? backup.drafts : []
  const imported = []
  for (const entry of entries) {
    try {
      imported.push({
        sourceId: entry?.id || null,
        name: String(entry?.name || '').trim() || 'Untitled resume',
        customName: Boolean(entry?.customName),
        updatedAt: Number(entry?.updatedAt) || Date.now(),
        document: normalizeDocument(entry.document),
      })
    } catch { /* skip invalid entries */ }
  }
  if (!imported.length) return 0

  ensureIndex()
  for (const meta of index.drafts) {
    try { localStorage.removeItem(draftKey(meta.id)) } catch { /* ignore */ }
  }
  index = { currentId: null, drafts: [] }
  const documents = new Map()
  for (const entry of imported) {
    const id = newDraftId()
    index.drafts.push({ id, name: entry.name, customName: entry.customName, updatedAt: entry.updatedAt })
    documents.set(id, entry.document)
    localStorage.setItem(draftKey(id), JSON.stringify(entry.document))
    if (backup.currentId && entry.sourceId === backup.currentId) {
      index.currentId = id
    }
  }
  if (!index.currentId) index.currentId = index.drafts[0].id
  doc = normalizeDocument(documents.get(index.currentId))
  clearHistory()
  revision += 1
  dirty = false
  localStorage.setItem(KEY, JSON.stringify(doc))
  writeIndex()
  notify({ type: 'replace' })
  return imported.length
}

export function save() {
  try {
    ensureIndex()
    const meta = currentMeta()
    if (!meta) throw new Error('No active draft')
    const blob = JSON.stringify(doc)
    localStorage.setItem(draftKey(index.currentId), blob)
    localStorage.setItem(KEY, blob)
    meta.updatedAt = Date.now()
    if (!meta.customName) meta.name = deriveName()
    writeIndex()
    dirty = false
    return { ok: true }
  } catch (err) {
    return { ok: false, message: `Could not save draft locally: ${err.message}` }
  }
}

export function load() {
  try {
    const existingIndex = readIndex()
    let loadedDoc = null
    if (existingIndex) {
      index = existingIndex
      const raw = localStorage.getItem(draftKey(index.currentId))
      if (raw) loadedDoc = JSON.parse(raw)
    } else {
      const raw = localStorage.getItem(KEY)
      if (raw) loadedDoc = JSON.parse(raw)
      ensureIndex(loadedDoc)
      if (loadedDoc) {
        const normalized = normalizeDocument(loadedDoc)
        localStorage.setItem(draftKey(index.currentId), JSON.stringify(normalized))
        writeIndex()
      }
    }
    ensureIndex(loadedDoc)
    if (loadedDoc) {
      doc = normalizeDocument(loadedDoc)
      dirty = false
      restoreHistory()
      return { ok: true, loaded: true }
    }
    return { ok: true, loaded: false }
  } catch (err) {
    return { ok: false, message: `Saved draft could not be read: ${err.message}` }
  }
}

export { KEY as STORAGE_KEY, INDEX_KEY, DRAFT_PREFIX }
