const SECTIONS = [
  ['experience', 'Experience', ['role', 'company', 'location', 'start', 'end']],
  ['education', 'Education', ['degree', 'institution', 'location', 'year', 'gpa']],
  ['projects', 'Projects', ['name', 'link']],
  ['certifications', 'Certifications', ['name', 'issuer', 'year']],
]

function labeledInput(label, value, path, multiline = false) {
  const wrap = document.createElement('label')
  wrap.textContent = label
  const input = document.createElement(multiline ? 'textarea' : 'input')
  if (!multiline) input.type = 'text'
  input.value = value ?? ''
  input.dataset.path = path
  wrap.append(input)
  return wrap
}

function sectionFieldset(doc, key, label, fields) {
  const set = document.createElement('fieldset')
  const legend = document.createElement('legend')
  legend.textContent = label
  set.append(legend)
  doc[key].forEach((entry, index) => {
    const box = document.createElement('div')
    box.className = 'entry'
    box.dataset.entryId = entry.id
    for (const field of fields) {
      box.append(labeledInput(field.replace(/^\w/, c => c.toUpperCase()), entry[field], `${key}.${index}.${field}`))
    }
    if (entry.bullets) {
      entry.bullets.forEach((bullet, bi) => {
        box.append(labeledInput(`Bullet ${bi + 1}`, bullet, `${key}.${index}.bullets.${bi}`, true))
      })
    }
    if (entry.items) {
      entry.items.forEach((item, ii) => {
        box.append(labeledInput(`Item ${ii + 1}`, item, `${key}.${index}.items.${ii}`))
      })
    }
    const remove = document.createElement('button')
    remove.type = 'button'
    remove.textContent = `Remove ${label} entry`
    remove.dataset.remove = `${key}.${index}`
    box.append(remove)
    set.append(box)
  })
  const add = document.createElement('button')
  add.type = 'button'
  add.textContent = `Add ${label} entry`
  add.dataset.add = key
  set.append(add)
  return set
}

export function renderEditor(doc, root) {
  const active = root.querySelector('input,textarea')?.dataset.path
  root.replaceChildren()
  root.append(labeledInput('Name', doc.contact.name, 'contact.name'))
  root.append(labeledInput('Title', doc.contact.title, 'contact.title'))
  root.append(labeledInput('Email', doc.contact.email, 'contact.email'))
  root.append(labeledInput('Phone', doc.contact.phone, 'contact.phone'))
  root.append(labeledInput('Location', doc.contact.location, 'contact.location'))
  root.append(labeledInput('LinkedIn', doc.contact.linkedin, 'contact.linkedin'))
  root.append(labeledInput('GitHub', doc.contact.github, 'contact.github'))
  root.append(labeledInput('Website', doc.contact.website, 'contact.website'))
  root.append(labeledInput('Summary', doc.summary, 'summary', true))
  for (const [key, label, fields] of SECTIONS) {
    root.append(sectionFieldset(doc, key, label, fields))
  }
  if (active) {
    const next = root.querySelector(`[data-path="${active}"]`)
    if (next) {
      next.focus()
      next.setSelectionRange(next.value.length, next.value.length)
    }
  }
}
