
import {
  useEffect,
  useRef,
  useState,
} from 'react'

export function useApiMutation(request) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const controllerRef = useRef(null)
  const lastPayloadRef = useRef(null)

  useEffect(() => {
    return () => {
      controllerRef.current?.abort()
    }
  }, [])

  async function execute(payload) {
    controllerRef.current?.abort()

    const controller = new AbortController()

    controllerRef.current = controller
    lastPayloadRef.current = payload

    setLoading(true)
    setError(null)
    setData(null)

    try {
      const response = await request(payload, {
        signal: controller.signal,
      })

      if (!controller.signal.aborted) {
        setData(response)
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

  function retry() {
    if (lastPayloadRef.current !== null) {
      return execute(lastPayloadRef.current)
    }
  }

  return {
    data,
    loading,
    error,
    execute,
    retry,
  }
}
