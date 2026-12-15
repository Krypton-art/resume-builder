function el(tag, text, className) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = String(text)
  if (className) node.className = className
  return node
}

function title(parent, text) {
  const section = el('section', null, 'paper-section')
  section.append(el('h2', text, 'paper-section-title'))
  parent.append(section)
  return section
}

function bulletList(parent, bullets) {
  const list = el('ul', null, 'paper-bullets')
  for (const bullet of bullets) {
    if (String(bullet).trim()) list.append(el('li', bullet))
  }
  if (list.children.length) parent.append(list)
}

function paperLine(parent, parts) {
  const line = el('p', null, 'paper-line')
  const values = parts.filter(Boolean)
  if (values.length) line.append(el('strong', values[0]))
  if (values.length > 1) {
    line.append(el('span', ` | ${values.slice(1).join(' | ')}`, 'paper-muted'))
  }
  parent.append(line)
}

function contactLink(text, href) {
  if (!href || !/^(https?:\/\/|mailto:)/i.test(href)) return el('span', text)
  const link = el('a', text)
  link.href = href
  return link
}

function renderHeader(root, doc) {
  const header = el('header', null, 'paper-header')
  header.append(el('h1', doc.contact.name || 'Your Name', 'paper-name'))
  if (doc.contact.title) header.append(el('p', doc.contact.title, 'paper-title'))

  const items = []
  const email = doc.contact.email.trim()
  if (email) items.push(contactLink(email, /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? `mailto:${email}` : ''))
  if (doc.contact.phone) items.push(el('span', doc.contact.phone))
  if (doc.contact.location) items.push(el('span', doc.contact.location))
  for (const key of ['linkedin', 'github', 'website']) {
    if (doc.contact[key]) items.push(contactLink(doc.contact[key], doc.contact[key]))
  }

  if (items.length) {
    const contact = el('p', null, 'paper-contact')
    items.forEach((item, i) => {
      if (i) contact.append(el('span', ' | ', 'paper-sep'))
      contact.append(item)
    })
    header.append(contact)
  }
  root.append(header)
}

export function renderDocument(doc, root) {
  root.replaceChildren()
  renderHeader(root, doc)

  if (doc.summary.trim()) {
    const section = title(root, 'Summary')
    section.append(el('p', doc.summary))
  }

  if (doc.experience.length) {
    const section = title(root, 'Experience')
    for (const item of doc.experience) {
      const node = el('article', null, 'paper-entry')
      node.dataset.entryId = item.id
      const head = el('div', null, 'paper-entry-head')
      head.append(el('h3', item.role || 'Role', 'paper-entry-title'))
      if (item.company) head.append(el('span', item.company, 'paper-entry-org'))
      const dates = [item.start, item.end].filter(Boolean).join(' - ')
      const meta = [dates, item.location].filter(Boolean).join(' | ')
      if (meta) head.append(el('span', meta, 'paper-entry-meta'))
      node.append(head)
      bulletList(node, item.bullets)
      section.append(node)
    }
  }

  const simpleSections = [
    ['Education', doc.education, e => [e.degree, e.institution, e.location, e.year, e.gpa]],
    ['Projects', doc.projects, e => [e.name, e.link]],
    ['Certifications', doc.certifications, e => [e.name, e.issuer, e.year]],
  ]
  for (const [label, items, parts] of simpleSections) {
    if (!items.length) continue
    const section = title(root, label)
    for (const item of items) {
      const node = el('div', null, 'paper-entry')
      node.dataset.entryId = item.id
      paperLine(node, parts(item))
      if (item.bullets) bulletList(node, item.bullets)
      section.append(node)
    }
  }

  const skillRows = doc.skills.filter(s => s.items.some(i => i.trim()))
  if (skillRows.length) {
    const section = title(root, 'Skills')
    for (const row of skillRows) {
      const node = el('div', null, 'paper-entry')
      node.dataset.entryId = row.id
      const line = el('p', null, 'paper-skill')
      line.append(el('strong', `${row.category}:`))
      const values = row.items.filter(Boolean).join(', ')
      if (values) line.append(document.createTextNode(` ${values}`))
      node.append(line)
      section.append(node)
    }
  }
}
