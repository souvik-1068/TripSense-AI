
import {
  describe,
  it,
  expect,
  vi,
  beforeEach,
  afterEach,
} from 'vitest'

import {
  render,
  screen,
  act,
  fireEvent,
  cleanup,
} from '@testing-library/react'

import BackendStatus from '../components/BackendStatus'
import { travelApi } from '../api/travelApi'

vi.mock('../api/travelApi', () => ({
  travelApi: {
    getHealth: vi.fn(),
  },
}))

function deferredResponse() {
  let resolve
  let reject

  const promise = new Promise((res, rej) => {
    resolve = res
    reject = rej
  })

  return {
    promise,
    resolve,
    reject,
  }
}

describe('BackendStatus', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    travelApi.getHealth.mockReset()
  })

  afterEach(() => {
    cleanup()
    vi.clearAllTimers()
    vi.useRealTimers()
  })

  it('displays Connecting during the initial request', () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Connecting')
  })

  it('disables refresh while a request is pending', () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    expect(
      screen.getByRole('button', {
        name: 'Refresh API status',
      })
    ).toBeDisabled()
  })

  it('displays Slow connection after five seconds', async () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(4999)
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Connecting')

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1)
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Slow connection')
  })

  it('displays API Online after a successful response', async () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    await act(async () => {
      response.resolve({
        status: 'healthy',
      })
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('API Online')

    expect(
      screen.getByRole('button', {
        name: 'Refresh API status',
      })
    ).toBeEnabled()
  })

  it('recovers from a slow connection', async () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Slow connection')

    await act(async () => {
      response.resolve({
        status: 'healthy',
      })
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('API Online')
  })

  it('displays API Offline after a failed request', async () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    render(<BackendStatus />)

    await act(async () => {
      response.reject(
        new Error('Backend unavailable')
      )
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('API Offline')

    expect(
      screen.getByRole('button', {
        name: 'Refresh API status',
      })
    ).toBeEnabled()
  })

  it('retries a failed health request successfully', async () => {
    const firstResponse = deferredResponse()
    const secondResponse = deferredResponse()

    travelApi.getHealth
      .mockReturnValueOnce(firstResponse.promise)
      .mockReturnValueOnce(secondResponse.promise)

    render(<BackendStatus />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000)
    })

    await act(async () => {
      firstResponse.reject(
        new Error('Backend unavailable')
      )
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('API Offline')

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Refresh API status',
      })
    )

    expect(
      travelApi.getHealth
    ).toHaveBeenCalledTimes(2)

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Connecting')

    await act(async () => {
      secondResponse.resolve({
        status: 'healthy',
      })
    })

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('API Online')
  })

  it('cleans up the pending timer on unmount', () => {
    const response = deferredResponse()

    travelApi.getHealth.mockReturnValue(response.promise)

    const initialTimers = vi.getTimerCount()

    const { unmount } = render(<BackendStatus />)

    expect(
      vi.getTimerCount()
    ).toBe(initialTimers + 1)

    unmount()

    expect(
      vi.getTimerCount()
    ).toBe(initialTimers)
  })
})
