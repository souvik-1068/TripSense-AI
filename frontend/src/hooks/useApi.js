
import {
  useCallback,
  useEffect,
  useState,
} from 'react'

export function useApi(request) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [requestVersion, setRequestVersion] = useState(0)

  const refetch = useCallback(() => {
    setRequestVersion((previous) => previous + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    async function loadData() {
      setLoading(true)
      setError(null)

      try {
        const result = await request({
          signal: controller.signal,
        })

        if (!controller.signal.aborted) {
          setData(result)
        }

      } catch (requestError) {
        if (!controller.signal.aborted) {
          setError(
            requestError.message ||
            'Something went wrong.'
          )
        }

      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    loadData()

    return () => {
      controller.abort()
    }
  }, [request, requestVersion])

  return {
    data,
    loading,
    error,
    refetch,
  }
}
