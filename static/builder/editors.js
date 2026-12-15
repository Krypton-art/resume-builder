const SECTIONS = [
  ['experience', 'Experience', 'role', ['role', 'company', 'location', 'start', 'end']],
  ['education', 'Education', 'degree', ['degree', 'institution', 'location', 'year', 'gpa']],
  ['projects', 'Projects', 'project', ['name', 'link']],
  ['skills', 'Skills', 'skill group', ['category']],
  ['certifications', 'Certifications', 'certification', ['name', 'issuer', 'year']],
]

const FIELD_LABELS = {
  name: 'Name', title: 'Title', email: 'Email', phone: 'Phone', location: 'Location',
  linkedin: 'LinkedIn', github: 'GitHub', website: 'Website', summary: 'Summary',
  role: 'Role', company: 'Company', start: 'Start date', end: 'End date',
  degree: 'Degree', institution: 'Institution', year: 'Year', gpa: 'GPA',
  link: 'URL', category: 'Category', issuer: 'Issuer',
}

function fieldLabel(field) {
  return FIELD_LABELS[field] || field.replace(/^\w/, c => c.toUpperCase())
}

function entryLabel(key, entry) {
  if (key === 'experience') return entry.role || 'New role'
  if (key === 'education') return entry.degree || 'New degree'
  if (key === 'projects') return entry.name || 'New project'
  if (key === 'skills') return entry.category || 'Skill group'
  return entry.name || 'New certification'
}

function labeledInput(label, value, path, { multiline = false, wide = false } = {}) {
  const field = document.createElement('label')
  field.className = wide ? 'field field--wide' : 'field'
  const caption = document.createElement('span')
  caption.textContent = label
  const input = document.createElement(multiline ? 'textarea' : 'input')
  if (!multiline) input.type = 'text'
  input.value = value ?? ''
  input.dataset.path = path
  field.append(caption, input)
  return field
}

function editorSection(index, heading, count, children) {
  const section = document.createElement('section')
  section.className = 'editor-section'
  const head = document.createElement('div')
  head.className = 'editor-section-head'
  const badge = document.createElement('span')
  badge.className = 'section-index'
  badge.textContent = index
  const title = document.createElement('h3')
  title.textContent = heading
  head.append(badge, title)
  if (count != null) {
    const caption = document.createElement('span')
    caption.className = 'section-count'
    caption.textContent = count
    head.append(caption)
  }
  section.append(head, ...children)
  return section
}

function entryList(doc, key, entryName, fields) {
  const list = document.createElement('div')
  list.className = 'entry-list'
  doc[key].forEach((entry, index) => {
    const card = document.createElement('article')
    card.className = 'entry-card'
    card.dataset.entryId = entry.id
    const head = document.createElement('div')
    head.className = 'entry-card-head'
    const number = document.createElement('span')
    number.className = 'entry-number'
    number.textContent = String(index + 1).padStart(2, '0')
    const title = document.createElement('span')
    title.className = 'entry-title'
    title.textContent = entryLabel(key, entry)
    const remove = document.createElement('button')
    remove.type = 'button'
    remove.className = 'entry-remove'
    remove.textContent = 'Remove'
    remove.dataset.remove = `${key}.${index}`
    remove.setAttribute('aria-label', `Remove ${entryName} ${index + 1}`)
    head.append(number, title, remove)

    const grid = document.createElement('div')
    grid.className = 'field-grid'
    for (const field of fields) {
      grid.append(labeledInput(fieldLabel(field), entry[field], `${key}.${index}.${field}`))
    }
    if (entry.bullets) {
      entry.bullets.forEach((bullet, i) => {
        const row = document.createElement('div')
        row.className = 'bullet-row'
        row.append(labeledInput(`Bullet ${i + 1}`, bullet, `${key}.${index}.bullets.${i}`, { multiline: true, wide: true }))
        const removeBullet = document.createElement('button')
        removeBullet.type = 'button'
        removeBullet.className = 'btn btn-quiet bullet-remove'
        removeBullet.textContent = 'Remove'
        removeBullet.dataset.removeBullet = `${key}.${index}.${i}`
        removeBullet.setAttribute('aria-label', `Remove bullet ${i + 1}`)
        row.append(removeBullet)
        grid.append(row)
      })
      const addBullet = document.createElement('button')
      addBullet.type = 'button'
      addBullet.className = 'btn btn-quiet btn-add-bullet'
      addBullet.textContent = '+ Add bullet'
      addBullet.dataset.addBullet = `${key}.${index}`
      grid.append(addBullet)
    }
    if (entry.items) {
      entry.items.forEach((item, i) => {
        const row = document.createElement('div')
        row.className = 'bullet-row'
        row.append(labeledInput(`Item ${i + 1}`, item, `${key}.${index}.items.${i}`, { wide: true }))
        const removeItem = document.createElement('button')
        removeItem.type = 'button'
        removeItem.className = 'btn btn-quiet bullet-remove'
        removeItem.textContent = 'Remove'
        removeItem.dataset.removeItem = `${key}.${index}.${i}`
        removeItem.setAttribute('aria-label', `Remove item ${i + 1}`)
        row.append(removeItem)
        grid.append(row)
      })
      const addItem = document.createElement('button')
      addItem.type = 'button'
      addItem.className = 'btn btn-quiet btn-add-bullet'
      addItem.textContent = '+ Add skill'
      addItem.dataset.addItem = `${key}.${index}`
      grid.append(addItem)
    }
    card.append(head, grid)
    list.append(card)
  })

  const add = document.createElement('button')
  add.type = 'button'
  add.className = 'btn btn-add'
  add.dataset.add = key
  add.textContent = `+ Add ${entryName}`
  return [list, add]
}

export function renderEditor(doc, root) {
  const active = root.querySelector('input,textarea')?.dataset.path
  root.replaceChildren()

  const contact = document.createElement('div')
  contact.className = 'field-grid'
  for (const [field, wide] of [['name', true], ['title', false], ['email', false], ['phone', false], ['location', true], ['linkedin', false], ['github', false], ['website', false]]) {
    contact.append(labeledInput(fieldLabel(field), doc.contact[field], `contact.${field}`, { wide }))
  }
  root.append(editorSection('01', 'Basics', null, [contact]))
  root.append(editorSection('02', 'Summary', null, [
    labeledInput('Professional summary', doc.summary, 'summary', { multiline: true, wide: true }),
  ]))

  SECTIONS.forEach(([key, heading, entryName, fields], i) => {
    const count = key === 'skills'
      ? `${doc.skills.reduce((n, s) => n + s.items.filter(Boolean).length, 0)} skills`
      : `${doc[key].length} ${doc[key].length === 1 ? 'entry' : 'entries'}`
    root.append(editorSection(String(i + 3).padStart(2, '0'), heading, count, entryList(doc, key, entryName, fields)))
  })

  if (active) {
    const next = root.querySelector(`[data-path="${active}"]`)
    if (next) {
      next.focus()
      next.setSelectionRange(next.value.length, next.value.length)
    }
  }
}
