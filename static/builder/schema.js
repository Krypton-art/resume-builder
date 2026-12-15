// Minimal client mirror of src/resume_builder/schema.py: normalize only, never authorize.
export const VERSION = 1
const MAX_STR = 2048
const MAX_SECTION = 50
const MAX_BULLETS = 12
const MAX_SKILL_ITEMS = 64
const MAX_SKILLS = 64
const CONTROL_CHARS = /[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g

const CONTACT_DEFAULTS = {
  name: '', title: '', email: '', phone: '', location: '',
  linkedin: '', github: '', website: '',
}
const ENTRY_DEFAULTS = {
  experience: {
    id: '', role: '', company: '', location: '',
    start: '', end: '', current: false, bullets: [],
  },
  education: { id: '', degree: '', institution: '', location: '', year: '', gpa: '' },
  projects: { id: '', name: '', link: '', bullets: [] },
  skills: { id: '', category: 'Languages', items: [] },
  certifications: { id: '', name: '', issuer: '', year: '' },
}
const URL_FIELDS = new Set(['linkedin', 'github', 'website', 'link'])
const ARRAY_KEYS = ['experience', 'education', 'projects', 'skills', 'certifications']

export function cleanText(value, limit = MAX_STR) {
  const text = value == null ? '' : String(value)
  return text.replace(CONTROL_CHARS, '').slice(0, limit)
}

const BARE_DOMAIN_RE = /^(?:www\.)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:[/?#]\S*)?$/

export function safeUrl(value) {
  const text = cleanText(value).trim()
  if (/^(?:https?:\/\/|mailto:)/i.test(text)) return text
  if (BARE_DOMAIN_RE.test(text)) return `https://${text}`
  return ''
}

export function editorUrlValue(value) {
  const text = cleanText(value).trim()
  if (!text) return ''
  if (/^(?:javascript|data|vbscript):/i.test(text.replace(/[\s\u0000-\u001f]/g, ''))) return ''
  return text
}

// Normalize editor state without erasing partial-but-safe URL drafts.
// The server still applies canonical safeUrl before review/export.
export function normalizeEditorDocument(document) {
  const normalized = normalizeDocument({
    ...document,
    contact: {
      ...document?.contact,
      linkedin: '',
      github: '',
      website: '',
    },
    projects: (Array.isArray(document?.projects) ? document.projects : []).map(p => ({ ...p, link: '' })),
  })
  normalized.contact.linkedin = editorUrlValue(document?.contact?.linkedin)
  normalized.contact.github = editorUrlValue(document?.contact?.github)
  normalized.contact.website = editorUrlValue(document?.contact?.website)
  normalized.projects.forEach((project, i) => {
    project.link = editorUrlValue(document?.projects?.[i]?.link)
  })
  return normalized
}

function newId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  if (typeof crypto !== 'undefined' && typeof crypto.getRandomValues === 'function') {
    const bytes = crypto.getRandomValues(new Uint8Array(16))
    bytes[6] = (bytes[6] & 0x0f) | 0x40
    bytes[8] = (bytes[8] & 0x3f) | 0x80
    const hex = Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`
  }
  return `id-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function normalizeEntry(section, value, used) {
  const raw = value && typeof value === 'object' ? value : {}
  const entry = { ...ENTRY_DEFAULTS[section], bullets: [], items: [] }
  for (const key of Object.keys(entry)) {
    if (key === 'id') continue
    if (key === 'bullets' || key === 'items') {
      const source = Array.isArray(raw[key]) ? raw[key] : []
      const limit = key === 'items' ? MAX_SKILL_ITEMS : MAX_BULLETS
      entry[key] = source.slice(0, limit).map(v => cleanText(v))
    } else if (key === 'current') {
      entry[key] = Boolean(raw[key])
    } else {
      entry[key] = URL_FIELDS.has(key) ? safeUrl(raw[key]) : cleanText(raw[key])
    }
  }
  let id = cleanText(raw.id)
  if (!id || used.has(id)) id = newId()
  used.add(id)
  entry.id = id
  return entry
}

export function normalizeDocument(document) {
  const raw = document && typeof document === 'object' ? document : {}
  if (raw.version !== VERSION) throw new Error(`unsupported_version:${raw.version}`)
  const out = { version: VERSION, summary: cleanText(raw.summary), ...Object.fromEntries(ARRAY_KEYS.map(k => [k, []])) }
  const contact = raw.contact && typeof raw.contact === 'object' ? raw.contact : {}
  out.contact = {}
  for (const [key, defaultVal] of Object.entries(CONTACT_DEFAULTS)) {
    out.contact[key] = URL_FIELDS.has(key) ? safeUrl(contact[key]) : cleanText(contact[key] ?? defaultVal)
  }
  const used = new Set()
  for (const section of ARRAY_KEYS) {
    const source = Array.isArray(raw[section]) ? raw[section] : []
    let entries = source.slice(0, MAX_SECTION).map(item => normalizeEntry(section, item, used))
    if (section === 'skills') {
      let total = 0
      const capped = []
      for (const entry of entries) {
        const remaining = MAX_SKILLS - total
        if (remaining <= 0) break
        entry.items = entry.items.slice(0, remaining)
        total += entry.items.length
        capped.push(entry)
      }
      entries = capped
    }
    out[section] = entries
  }
  return out
}
