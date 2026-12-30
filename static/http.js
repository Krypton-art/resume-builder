export class HttpError extends Error {
  constructor(message, { status = 0, retryable = false, code = '' } = {}) {
    super(message)
    this.name = 'HttpError'
    this.status = status
    this.retryable = retryable
    this.code = code
  }
}

export function isRetryableStatus(status) {
  return status === 408 || status === 425 || status === 429 || status >= 500
}

export async function readError(res) {
  const data = await res.json().catch(() => ({}))
  const raw = data?.error
  const message = (raw && typeof raw === 'object' ? raw.message : raw) || `Request failed (${res.status})`
  const code = raw && typeof raw === 'object' ? raw.code || '' : ''
  return new HttpError(String(message), {
    status: res.status,
    retryable: isRetryableStatus(res.status),
    code,
  })
}

const defaultSleep = ms => new Promise(resolve => setTimeout(resolve, ms))

async function attemptOnce(url, options, { fetchImpl, timeoutMs, externalSignal }) {
  if (externalSignal?.aborted) {
    const err = new Error('Request aborted')
    err.name = 'AbortError'
    throw err
  }
  const controller = new AbortController()
  let timedOut = false
  const onAbort = () => controller.abort()
  externalSignal?.addEventListener('abort', onAbort, { once: true })
  const timer = timeoutMs > 0
    ? setTimeout(() => {
        timedOut = true
        controller.abort()
      }, timeoutMs)
    : null
  try {
    const res = await fetchImpl(url, { ...options, signal: controller.signal })
    if (res.ok) return res
    throw await readError(res)
  } catch (err) {
    if (err?.name === 'AbortError') {
      if (!timedOut) throw err
      throw new HttpError('Request timed out. Please try again.', {
        retryable: true,
        code: 'timeout',
      })
    }
    if (err instanceof HttpError) throw err
    throw new HttpError(err?.message || 'Network request failed. Check your connection and try again.', {
      retryable: true,
    })
  } finally {
    if (timer) clearTimeout(timer)
    externalSignal?.removeEventListener('abort', onAbort)
  }
}

export async function fetchWithRetry(url, options = {}, config = {}) {
  const {
    retries = 2,
    baseDelay = 300,
    timeoutMs = 20000,
    fetchImpl = globalThis.fetch,
    sleep = defaultSleep,
  } = config
  const externalSignal = options.signal
  let lastError = null
  for (let attempt = 0; attempt <= retries; attempt += 1) {
    try {
      return await attemptOnce(url, options, { fetchImpl, timeoutMs, externalSignal })
    } catch (err) {
      if (err?.name === 'AbortError') throw err
      lastError = err instanceof HttpError
        ? err
        : new HttpError(err?.message || 'Network request failed.', { retryable: true })
      if (!lastError.retryable || attempt === retries) throw lastError
      await sleep(baseDelay * 2 ** attempt)
    }
  }
  throw lastError || new HttpError('Request failed.')
}
