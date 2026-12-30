import assert from 'node:assert/strict'
import { MAX_UPLOAD_BYTES, draftNameFromImport, validateUploadFile } from '../static/builder/upload.js'

assert.equal(MAX_UPLOAD_BYTES, 10 * 1024 * 1024)

assert.equal(validateUploadFile({ name: 'resume.pdf', size: 1024 }), '')
assert.equal(validateUploadFile({ name: 'RESUME.DOCX', size: 1024 }), '')
assert.equal(validateUploadFile({ name: 'resume.txt', size: 1024 }), '')
assert.equal(validateUploadFile({ name: 'resume.pdf', size: MAX_UPLOAD_BYTES }), '')
assert.match(validateUploadFile({ name: 'resume.exe', size: 1024 }), /PDF, DOCX, or TXT/)
assert.match(validateUploadFile({ name: 'resume', size: 1024 }), /PDF, DOCX, or TXT/)
assert.match(validateUploadFile({ name: 'resume.pdf', size: 0 }), /empty/)
assert.match(validateUploadFile({ name: 'resume.pdf', size: MAX_UPLOAD_BYTES + 1 }), /10 MB/)

assert.equal(draftNameFromImport({ contact: { name: '  Ada Lovelace ' } }, 'file.txt'), 'Ada Lovelace')
assert.equal(draftNameFromImport({ contact: { name: '' } }, 'jane_doe-resume.pdf'), 'jane doe resume')
assert.equal(draftNameFromImport({ contact: {} }, ''), 'Imported resume')

console.log('JS upload validation check passed')
