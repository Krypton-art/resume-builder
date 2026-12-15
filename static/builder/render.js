function el(tag, text, className) {
  const node = document.createElement(tag)
  if (text != null) node.textContent = String(text)
  if (className) node.className = className
  return node
}

function title(parent, text) {
  parent.append(el('h2', text))
}

function bulletList(parent, bullets) {
  const list = el('ul')
  for (const bullet of bullets) {
    if (String(bullet).trim()) list.append(el('li', bullet))
  }
  parent.append(list)
}

function entry(parent, className) {
  const node = el('div', null, className || 'entry')
  parent.append(node)
  return node
}

export function renderDocument(doc, root) {
  root.replaceChildren()
  const head = el('h1', doc.contact.name || 'Your Name')
  root.append(head)
  const contact = [
    doc.contact.title, doc.contact.email, doc.contact.phone, doc.contact.location,
    doc.contact.linkedin, doc.contact.github, doc.contact.website,
  ].filter(Boolean).join(' | ')
  if (contact) root.append(el('p', contact))

  if (doc.summary.trim()) {
    title(root, 'Summary')
    root.append(el('p', doc.summary))
  }

  if (doc.experience.length) {
    title(root, 'Experience')
    for (const item of doc.experience) {
      const node = entry(root)
      node.dataset.entryId = item.id
      node.append(el('h3', [item.role, item.company].filter(Boolean).join(' - ')))
      const dates = [item.start, item.end].filter(Boolean).join(' - ')
      if (dates || item.location) node.append(el('p', [dates, item.location].filter(Boolean).join(' | ')))
      bulletList(node, item.bullets)
    }
  }

  const simpleSections = [
    ['Education', doc.education, e => [e.degree, e.institution, e.location, e.year, e.gpa].filter(Boolean).join(' - ')],
    ['Projects', doc.projects, e => [e.name, e.link].filter(Boolean).join(' - ')],
    ['Certifications', doc.certifications, e => [e.name, e.issuer, e.year].filter(Boolean).join(' - ')],
  ]
  for (const [label, items, line] of simpleSections) {
    if (!items.length) continue
    title(root, label)
    for (const item of items) {
      const node = entry(root)
      node.dataset.entryId = item.id
      node.append(el('p', line(item)))
      if (item.bullets) bulletList(node, item.bullets)
    }
  }

  const skillRows = doc.skills.filter(s => s.items.some(i => i.trim()))
  if (skillRows.length) {
    title(root, 'Skills')
    for (const row of skillRows) {
      const node = entry(root)
      node.dataset.entryId = row.id
      node.append(el('p', `${row.category}: ${row.items.filter(Boolean).join(', ')}`))
    }
  }
}
