// Minimal browser error boundary: surfaces unexpected errors instead of
// failing silently, without hiding the rest of the page. No framework needed.
const banner = document.getElementById('app-error')
let installed = false

function show(message) {
  if (!banner) return
  const text = banner.querySelector('.app-error-text')
  if (text) text.textContent = message
  banner.hidden = false
}

export function installErrorBoundary() {
  if (installed || typeof window === 'undefined') return
  installed = true
  window.addEventListener('error', event => {
    show(`Something went wrong: ${event.message || 'unexpected error'}. Your local drafts are still saved in this browser.`)
  })
  window.addEventListener('unhandledrejection', event => {
    const reason = event.reason
    const detail = reason?.message || String(reason || 'unexpected error')
    show(`Something went wrong: ${detail}. Your local drafts are still saved in this browser.`)
  })
  if (banner && !banner.dataset.wired) {
    banner.dataset.wired = '1'
    const dismiss = banner.querySelector('[data-action="dismiss-error"]')
    dismiss?.addEventListener('click', () => {
      banner.hidden = true
    })
  }
}

installErrorBoundary()
