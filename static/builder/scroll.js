/**
 * Run a DOM update while preserving scroll positions of the given elements
 * (window/document scrolling, editor pane, preview pane). Re-throws errors
 * after restoring so callers still see failures.
 */
export function preserveScroll(targets, fn) {
  const snapshots = []
  for (const target of targets) {
    if (!target) continue
    if (typeof target.scrollTop === 'number' || typeof target.scrollLeft === 'number') {
      snapshots.push({
        target,
        top: target.scrollTop || 0,
        left: target.scrollLeft || 0,
      })
    }
  }
  try {
    return fn()
  } finally {
    for (const { target, top, left } of snapshots) {
      if (typeof target.scrollTop === 'number') target.scrollTop = top
      if (typeof target.scrollLeft === 'number') target.scrollLeft = left
    }
  }
}

export function windowScrollTarget() {
  if (typeof window === 'undefined') return null
  return {
    get scrollTop() { return window.scrollY },
    set scrollTop(value) { window.scrollTo(window.scrollX, value) },
    get scrollLeft() { return window.scrollX },
    set scrollLeft(value) { window.scrollTo(value, window.scrollY) },
  }
}
