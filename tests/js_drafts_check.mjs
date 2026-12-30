import assert from 'node:assert/strict'

class MockStorage {
  constructor() { this.map = new Map() }
  getItem(key) { return this.map.has(key) ? this.map.get(key) : null }
  setItem(key, value) { this.map.set(key, String(value)) }
  removeItem(key) { this.map.delete(key) }
}

globalThis.localStorage = new MockStorage()
globalThis.sessionStorage = new MockStorage()

const store = await import('../static/builder/store.js')

const loaded = store.load()
assert.equal(loaded.ok, true)

// First save creates a single named draft derived from the contact name.
store.replaceDocument({ version: 1, contact: { name: 'Ada Lovelace', email: 'ada@example.com' } })
assert.equal(store.save().ok, true)
let drafts = store.listDrafts()
assert.equal(drafts.length, 1)
assert.equal(drafts[0].name, 'Ada Lovelace')
const firstId = store.getCurrentDraftId()
assert.equal(drafts[0].id, firstId)

// Creating a second draft switches to a blank document.
const secondId = store.createDraft('Second Draft')
assert.equal(store.getDocument().contact.name, '')
assert.equal(store.listDrafts().length, 2)

// Switching back restores the first draft.
assert.equal(store.switchDraft(firstId), true)
assert.equal(store.getDocument().contact.name, 'Ada Lovelace')

// Renaming sticks across later saves.
store.renameDraft(firstId, 'Main Resume')
store.save()
drafts = store.listDrafts()
assert.equal(drafts.find(d => d.id === firstId).name, 'Main Resume')

// Undo/redo: rapid same-field edits coalesce into a single step.
store.replaceDocument({ version: 1, contact: { name: 'Base' } })
store.update('contact.name', 'A')
store.update('contact.name', 'AB')
assert.equal(store.getDocument().contact.name, 'AB')
assert.equal(store.canUndo(), true)
assert.equal(store.undo(), true)
assert.equal(store.getDocument().contact.name, 'Base')
assert.equal(store.canRedo(), true)
assert.equal(store.redo(), true)
assert.equal(store.getDocument().contact.name, 'AB')

// Structural replaces are undoable too.
store.replaceDocument({ version: 1, contact: { name: 'Replaced' } })
assert.equal(store.getDocument().contact.name, 'Replaced')
assert.equal(store.undo(), true)
assert.equal(store.getDocument().contact.name, 'AB')

// Deleting a non-current draft keeps the current one.
assert.equal(store.deleteDraft(secondId), true)
assert.equal(store.listDrafts().length, 1)

// Deleting the last draft leaves a fresh blank one.
assert.equal(store.deleteDraft(firstId), true)
assert.equal(store.listDrafts().length, 1)
assert.notEqual(store.getCurrentDraftId(), firstId)
assert.equal(store.getDocument().contact.name, '')

// Duplicate draft copies content and switches to the copy.
store.replaceDocument({ version: 1, contact: { name: 'Copy Source', email: 'copy@example.com' } })
store.save()
const sourceId = store.getCurrentDraftId()
const dupId = store.duplicateDraft()
assert.ok(dupId)
assert.equal(store.getDocument().contact.name, 'Copy Source')
assert.equal(store.listDrafts().length, 2)
assert.equal(store.listDrafts().find(d => d.id === dupId).name, 'Copy Source copy')

// Export-all captures every draft with its document.
const backup = store.exportAllDrafts()
assert.equal(backup.drafts.length, 2)
assert.ok(backup.drafts.some(d => d.document.contact.name === 'Copy Source'))

// Delete-all leaves one fresh blank draft.
store.deleteAllDrafts()
assert.equal(store.listDrafts().length, 1)
assert.equal(store.getDocument().contact.name, '')

// Backup restore round-trip: export all, wipe, import back.
store.replaceDocument({ version: 1, contact: { name: 'Restore Me', email: 'restore@example.com' } })
store.save()
const backup2 = store.exportAllDrafts()
store.deleteAllDrafts()
assert.equal(store.getDocument().contact.name, '')
const restoredCount = store.importAllDrafts(backup2)
assert.equal(restoredCount, 1)
assert.equal(store.getDocument().contact.name, 'Restore Me')
assert.equal(store.listDrafts()[0].name, 'Restore Me')

// Undo history survives a reload via sessionStorage.
store.replaceDocument({ version: 1, contact: { name: 'HistBase' } })
store.save()
store.update('contact.name', 'HistEdit')
store.save()
store.load()
assert.equal(store.getDocument().contact.name, 'HistEdit')
assert.equal(store.canUndo(), true)
assert.equal(store.undo(), true)
assert.equal(store.getDocument().contact.name, 'HistBase')

// Uploading into a non-empty workspace creates a new draft and keeps the old one.
const priorCount = store.listDrafts().length
const priorId = store.getCurrentDraftId()
const importedId = store.createDraftFrom(
  { version: 1, contact: { name: 'Imported Person', email: 'imported@example.com' } },
  '',
)
assert.equal(store.getCurrentDraftId(), importedId)
assert.equal(store.getDocument().contact.name, 'Imported Person')
assert.equal(store.listDrafts().length, priorCount + 1)
assert.ok(store.listDrafts().some(d => d.id === priorId))
assert.equal(store.listDrafts().find(d => d.id === importedId).name, 'Imported Person')

const namedId = store.createDraftFrom({ version: 1 }, 'Uploaded File')
assert.equal(store.listDrafts().find(d => d.id === namedId).name, 'Uploaded File')
assert.equal(store.listDrafts().find(d => d.id === importedId).name, 'Imported Person')

console.log('JS drafts/undo check passed')
