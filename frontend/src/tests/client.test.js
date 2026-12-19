
import {
  describe,
  it,
  expect,
  vi,
} from 'vitest'

import {
  apiRequest,
  ApiError,
} from '../api/client'

function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
    },
  })
}

describe('apiRequest', () => {
  it('handles a successful GET request', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ status: 'healthy' })
    )

    vi.stubGlobal('fetch', fetchMock)

    const result = await apiRequest('/health')

    expect(result).toEqual({
      status: 'healthy',
    })

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/health'),
      expect.objectContaining({
        method: 'GET',
      })
    )
  })

  it('sends a JSON POST request', async () => {
    const payload = {
      destination: 'Goa',
      days: 4,
    }

    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({ total_cost: 14960 })
    )

    vi.stubGlobal('fetch', fetchMock)

    await apiRequest('/budget/estimate', {
      method: 'POST',
      body: payload,
    })

    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringContaining('/budget/estimate'),
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify(payload),
        headers: expect.objectContaining({
          'Content-Type': 'application/json',
        }),
      })
    )
  })

  it('handles service validation errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          detail: 'Unsupported destination',
        }, 422)
      )
    )

    await expect(
      apiRequest('/budget/estimate')
    ).rejects.toMatchObject({
      name: 'ApiError',
      status: 422,
      message: 'Unsupported destination',
    })
  })

  it('handles structured validation errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          detail: [
            {
              field: 'body.days',
              message: 'Invalid duration',
            },
          ],
        }, 422)
      )
    )

    await expect(
      apiRequest('/trips/plan')
    ).rejects.toThrow(
      'body.days: Invalid duration'
    )
  })

  it('handles internal server errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          detail: 'An unexpected server error occurred.',
        }, 500)
      )
    )

    await expect(
      apiRequest('/health')
    ).rejects.toMatchObject({
      status: 500,
    })
  })

  it('handles network failures', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(
        new TypeError('Failed to fetch')
      )
    )

    await expect(
      apiRequest('/health')
    ).rejects.toThrow('Unable to connect')
  })

  it('rejects unexpected non-JSON responses', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response('<html>Error</html>', {
          status: 200,
          headers: {
            'Content-Type': 'text/html',
          },
        })
      )
    )

    await expect(
      apiRequest('/health')
    ).rejects.toBeInstanceOf(ApiError)
  })

  it('handles malformed JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response('invalid json', {
          headers: {
            'Content-Type': 'application/json',
          },
        })
      )
    )

    await expect(
      apiRequest('/health')
    ).rejects.toThrow('invalid JSON')
  })

  it('handles request timeouts', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(
        (_url, { signal }) =>
          new Promise((_resolve, reject) => {
            signal.addEventListener(
              'abort',
              () => reject(
                new DOMException(
                  'Aborted',
                  'AbortError'
                )
              ),
              { once: true }
            )
          })
      )
    )

    await expect(
      apiRequest('/health', {
        timeout: 10,
      })
    ).rejects.toThrow('timed out')
  })

  it('supports external cancellation', async () => {
    const controller = new AbortController()

    vi.stubGlobal(
      'fetch',
      vi.fn().mockImplementation(
        (_url, { signal }) =>
          new Promise((_resolve, reject) => {
            signal.addEventListener(
              'abort',
              () => reject(
                new DOMException(
                  'Aborted',
                  'AbortError'
                )
              ),
              { once: true }
            )
          })
      )
    )

    const request = apiRequest('/health', {
      signal: controller.signal,
    })

    controller.abort()

    await expect(request).rejects.toMatchObject({
      name: 'AbortError',
    })
  })
})
