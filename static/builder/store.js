import { editorUrlValue, normalizeDocument, normalizeEditorDocument } from './schema.js'

const KEY = 'resume-builder-document-v1'
let doc = normalizeDocument({ version: 1 })
let revision = 0
let dirty = false
const listeners = new Set()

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

export function update(path, value, { structural = false } = {}) {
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

export function replaceDocument(next, { silent = false, resetRevision = false, markDirty = true } = {}) {
  doc = normalizeDocument(next)
  revision = resetRevision ? 0 : revision + 1
  dirty = markDirty
  if (!silent) notify({ type: 'replace' })
}

export function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(doc))
    dirty = false
    return { ok: true }
  } catch (err) {
    return { ok: false, message: `Could not save draft locally: ${err.message}` }
  }
}

export function load() {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return { ok: true, loaded: false }
    replaceDocument(JSON.parse(raw), { silent: true, markDirty: false })
    return { ok: true, loaded: true }
  } catch (err) {
    return { ok: false, message: `Saved draft could not be read: ${err.message}` }
  }
}

export { KEY as STORAGE_KEY }
