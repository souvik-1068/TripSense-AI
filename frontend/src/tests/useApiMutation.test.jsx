
import {
  describe,
  it,
  expect,
  vi,
} from 'vitest'

import {
  renderHook,
  act,
} from '@testing-library/react'

import { useApiMutation } from '../hooks/useApiMutation'

describe('useApiMutation', () => {
  it('starts with an idle state', () => {
    const { result } = renderHook(() =>
      useApiMutation(vi.fn())
    )

    expect(result.current.data).toBeNull()
    expect(result.current.error).toBeNull()
    expect(result.current.loading).toBe(false)
  })

  it('stores a successful API response', async () => {
    const request = vi.fn().mockResolvedValue({
      total_cost: 14960,
    })

    const { result } = renderHook(() =>
      useApiMutation(request)
    )

    await act(async () => {
      await result.current.execute({
        destination: 'Goa',
      })
    })

    expect(result.current.data).toEqual({
      total_cost: 14960,
    })

    expect(result.current.loading).toBe(false)
    expect(result.current.error).toBeNull()
  })

  it('stores API errors', async () => {
    const request = vi.fn().mockRejectedValue(
      new Error('Backend unavailable')
    )

    const { result } = renderHook(() =>
      useApiMutation(request)
    )

    await act(async () => {
      await result.current.execute({})
    })

    expect(result.current.error)
      .toBe('Backend unavailable')

    expect(result.current.loading).toBe(false)
    expect(result.current.data).toBeNull()
  })

  it('retries the previous request', async () => {
    const request = vi.fn()
      .mockRejectedValueOnce(
        new Error('Network failure')
      )
      .mockResolvedValueOnce({
        status: 'success',
      })

    const payload = {
      destination: 'Jaipur',
      days: 3,
    }

    const { result } = renderHook(() =>
      useApiMutation(request)
    )

    await act(async () => {
      await result.current.execute(payload)
    })

    await act(async () => {
      await result.current.retry()
    })

    expect(request).toHaveBeenCalledTimes(2)

    expect(request).toHaveBeenLastCalledWith(
      payload,
      expect.objectContaining({
        signal: expect.anything(),
      })
    )

    expect(result.current.data).toEqual({
      status: 'success',
    })

    expect(result.current.error).toBeNull()
  })

  it('does not retry before the first request', async () => {
    const request = vi.fn()

    const { result } = renderHook(() =>
      useApiMutation(request)
    )

    await act(async () => {
      await result.current.retry()
    })

    expect(request).not.toHaveBeenCalled()
  })

  it('cancels an active request on unmount', () => {
    let requestSignal

    const request = vi.fn(
      (_payload, { signal }) => {
        requestSignal = signal

        return new Promise(() => {})
      }
    )

    const { result, unmount } = renderHook(() =>
      useApiMutation(request)
    )

    act(() => {
      result.current.execute({})
    })

    expect(requestSignal.aborted).toBe(false)

    unmount()

    expect(requestSignal.aborted).toBe(true)
  })
})
