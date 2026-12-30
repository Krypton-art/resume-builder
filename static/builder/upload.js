export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024
export const ALLOWED_UPLOAD_EXTENSIONS = ['.pdf', '.docx', '.txt']

export function validateUploadFile(file) {
  const name = String(file?.name || '')
  const dot = name.lastIndexOf('.')
  const extension = dot >= 0 ? name.slice(dot).toLowerCase() : ''
  if (!ALLOWED_UPLOAD_EXTENSIONS.includes(extension)) {
    return 'Unsupported file type. Upload a PDF, DOCX, or TXT file.'
  }
  if (!file.size) return 'That file is empty. Choose a resume file with content.'
  if (file.size > MAX_UPLOAD_BYTES) return 'That file is too large. The limit is 10 MB.'
  return ''
}

export function draftNameFromImport(doc, filename) {
  const contactName = String(doc?.contact?.name || '').trim()
  if (contactName) return contactName
  const stem = String(filename || '')
    .replace(/\.[^.]+$/, '')
    .replace(/[_-]+/g, ' ')
    .trim()
  return stem || 'Imported resume'
}
