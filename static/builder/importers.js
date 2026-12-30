import { normalizeDocument } from './schema.js?v=6'

export function parseToDocument(payload) {
  const parsed = payload?.parsed || {}
  const contact = parsed.contact || {}
  const experience = (parsed.experience?.entries || []).map(entry => {
    const match = String(entry.dates || '').match(/(\d{4})\s*(?:-|to)\s*(present|current|\d{4})/i)
    let start = '', end = '', current = false
    if (match) {
      start = match[1]
      current = /present|current/i.test(match[2])
      end = current ? '' : match[2]
    }
    return {
      role: entry.role || '',
      company: entry.company || '',
      bullets: (entry.bullets || []).filter(Boolean),
      start, end, current,
    }
  })
  const byCategory = parsed.skills?.by_category || {}
  const skills = Object.entries(byCategory).map(([category, items]) => ({
    category,
    items: Array.isArray(items) ? items : [],
  }))
  if (!skills.length && Array.isArray(parsed.skills?.all) && parsed.skills.all.length) {
    skills.push({ category: 'Skills', items: parsed.skills.all })
  }
  const education = (parsed.education || []).map(entry => ({
    degree: entry.degree || '',
    institution: entry.institution || '',
    year: entry.year || '',
    gpa: entry.gpa || '',
  }))
  const projects = (parsed.projects || []).map(entry => ({
    name: entry.name || '',
    link: entry.link || '',
    bullets: (entry.bullets || []).filter(Boolean),
  }))
  const certifications = (parsed.certifications || []).map(entry => ({
    name: entry.name || '',
    issuer: entry.issuer || '',
    year: entry.year || '',
  }))
  return normalizeDocument({
    version: 1,
    contact: {
      name: contact.name || '',
      email: contact.email || '',
      phone: contact.phone || '',
      location: contact.location || '',
      linkedin: contact.linkedin || '',
      github: contact.github || '',
    },
    summary: parsed.summary || '',
    experience,
    education,
    projects,
    skills,
    certifications,
  })
}
