
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(message, status = null, details = null) {
    super(message)

    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

function getErrorMessage(data, status) {
  if (typeof data?.detail === 'string') {
    return data.detail
  }

  if (Array.isArray(data?.detail)) {
    return data.detail
      .map((error) => {
        const field = error.field || 'Request'
        return `${field}: ${error.message}`
      })
      .join('; ')
  }

  return `Request failed with status ${status}.`
}

export async function apiRequest(
  endpoint,
  {
    method = 'GET',
    body,
    signal,
    timeout = 120000,
  } = {}
) {
  const controller = new AbortController()

  let timedOut = false

  const handleAbort = () => controller.abort()

  if (signal?.aborted) {
    controller.abort()
  } else {
    signal?.addEventListener('abort', handleAbort, {
      once: true,
    })
  }

  const timeoutId = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeout)

  try {
    const response = await fetch(
      `${API_BASE_URL}${endpoint}`,
      {
        method,
        headers: {
          Accept: 'application/json',
          ...(body !== undefined && {
            'Content-Type': 'application/json',
          }),
        },
        body:
          body !== undefined
            ? JSON.stringify(body)
            : undefined,
        signal: controller.signal,
      }
    )

    const contentType =
      response.headers.get('content-type') || ''

    const data = contentType.includes('application/json')
      ? await response.json()
      : null

    if (!response.ok) {
      throw new ApiError(
        getErrorMessage(data, response.status),
        response.status,
        data?.detail
      )
    }

    if (data === null) {
      throw new ApiError(
        'The server returned an unexpected response.',
        response.status
      )
    }

    return data

  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }

    if (timedOut) {
      throw new ApiError(
        'The request timed out. Please try again.'
      )
    }

    if (signal?.aborted) {
      throw error
    }

    if (error instanceof SyntaxError) {
      throw new ApiError(
        'The server returned invalid JSON.'
      )
    }

    if (error instanceof TypeError) {
      throw new ApiError(
        'Unable to connect to the server. Check that the backend is running.'
      )
    }

    throw error

  } finally {
    clearTimeout(timeoutId)

    signal?.removeEventListener(
      'abort',
      handleAbort
    )
  }
}
