
import {
  describe,
  it,
  expect,
  vi,
  beforeEach,
  afterEach,
} from 'vitest'

import { apiRequest } from '../api/client'
import { travelApi } from '../api/travelApi'

function mockPendingRequest() {
  const fetchMock = vi.fn().mockImplementation(
    (_url, { signal }) =>
      new Promise((_resolve, reject) => {
        signal.addEventListener(
          'abort',
          () => reject(
            new DOMException('Aborted', 'AbortError')
          ),
          { once: true }
        )
      })
  )

  vi.stubGlobal('fetch', fetchMock)

  return fetchMock
}

describe('API timeout configuration', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.clearAllTimers()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('uses a default timeout of 120 seconds', async () => {
    const fetchMock = mockPendingRequest()

    const request = apiRequest('/health')

    const assertion = expect(request).rejects.toThrow(
      'The request timed out'
    )

    const signal = fetchMock.mock.calls[0][1].signal

    await vi.advanceTimersByTimeAsync(119999)

    expect(signal.aborted).toBe(false)

    await vi.advanceTimersByTimeAsync(1)

    expect(signal.aborted).toBe(true)

    await assertion
  })

  it('allows 180 seconds for transport requests', async () => {
    const fetchMock = mockPendingRequest()

    const request = travelApi.recommendTransport({
      destination: 'Goa',
      latitude: 15.5439,
      longitude: 73.7553,
    })

    const assertion = expect(request).rejects.toThrow(
      'The request timed out'
    )

    const signal = fetchMock.mock.calls[0][1].signal

    await vi.advanceTimersByTimeAsync(179999)

    expect(signal.aborted).toBe(false)

    await vi.advanceTimersByTimeAsync(1)

    expect(signal.aborted).toBe(true)

    await assertion
  })

  it('allows a custom transport timeout', async () => {
    const fetchMock = mockPendingRequest()

    const request = travelApi.recommendTransport(
      {
        destination: 'Goa',
        latitude: 15.5439,
        longitude: 73.7553,
      },
      {
        timeout: 1000,
      }
    )

    const assertion = expect(request).rejects.toThrow(
      'The request timed out'
    )

    const signal = fetchMock.mock.calls[0][1].signal

    await vi.advanceTimersByTimeAsync(999)

    expect(signal.aborted).toBe(false)

    await vi.advanceTimersByTimeAsync(1)

    expect(signal.aborted).toBe(true)

    await assertion
  })
})
