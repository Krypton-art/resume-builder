import { normalizeDocument } from './schema.js'

const KEY = 'resume-builder-document-v1'
let doc = normalizeDocument({ version: 1 })
let revision = 0
const listeners = new Set()

export function getDocument() { return doc }
export function getRevision() { return revision }

export function subscribe(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

function notify() {
  for (const fn of listeners) fn(doc)
}

export function update(path, value) {
  const next = structuredClone(doc)
  const parts = path.split('.')
  let target = next
  for (const part of parts.slice(0, -1)) target = target[part]
  target[parts.at(-1)] = value
  doc = normalizeDocument(next)
  revision += 1
  notify()
}

export function replaceDocument(next, { silent = false } = {}) {
  doc = normalizeDocument(next)
  revision += 1
  if (!silent) notify()
}

export function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(doc))
    return { ok: true }
  } catch (err) {
    return { ok: false, message: `Could not save draft locally: ${err.message}` }
  }
}

export function load() {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return { ok: true, loaded: false }
    replaceDocument(JSON.parse(raw), { silent: true })
    return { ok: true, loaded: true }
  } catch (err) {
    return { ok: false, message: `Saved draft could not be read: ${err.message}` }
  }
}

export { KEY as STORAGE_KEY }
