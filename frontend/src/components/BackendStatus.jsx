
import { useEffect, useState } from 'react'
import {
  LoaderCircle,
  RefreshCw,
  Wifi,
  WifiOff,
  Clock,
} from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApi } from '../hooks/useApi'

export default function BackendStatus() {
  const { data, loading, error, refetch } = useApi(
    travelApi.getHealth
  )

  const [slowConnection, setSlowConnection] = useState(false)

  useEffect(() => {
    if (!loading) {
      return
    }

    const timer = setTimeout(() => {
      setSlowConnection(true)
    }, 5000)

    return () => clearTimeout(timer)
  }, [loading])

  const handleRefresh = () => {
    setSlowConnection(false)
    refetch()
  }

  const isOnline =
    !loading && !error && data?.status === 'healthy'

  let statusLabel
  let statusClass
  let StatusIcon
  let description

  if (loading && slowConnection) {
    statusLabel = 'Slow connection'
    statusClass = 'text-amber-600'
    StatusIcon = Clock
    description =
      'The backend may be starting. Please wait.'
  } else if (loading) {
    statusLabel = 'Connecting'
    statusClass = 'text-slate-500'
    StatusIcon = LoaderCircle
    description = 'Connecting to the TripSense AI API.'
  } else if (isOnline) {
    statusLabel = 'API Online'
    statusClass = 'text-emerald-600'
    StatusIcon = Wifi
    description = 'The backend is healthy.'
  } else {
    statusLabel = 'API Offline'
    statusClass = 'text-red-600'
    StatusIcon = WifiOff
    description =
      'Unable to connect to the backend. Click retry.'
  }

  return (
    <div className="flex items-center gap-2">
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        title={description}
        className={`flex items-center gap-1.5 text-xs font-medium sm:text-sm ${statusClass}`}
      >
        <StatusIcon
          size={16}
          aria-hidden="true"
          className={
            loading && !slowConnection
              ? 'animate-spin'
              : ''
          }
        />

        <span>{statusLabel}</span>
      </div>

      <button
        type="button"
        onClick={handleRefresh}
        disabled={loading}
        aria-label="Refresh API status"
        title="Refresh API status"
        className="rounded-md p-1.5 text-slate-500 transition-colors hover:bg-slate-100 hover:text-teal-600 focus-visible:outline-2 focus-visible:outline-teal-600 disabled:cursor-not-allowed disabled:opacity-40"
      >
        <RefreshCw size={14} aria-hidden="true" />
      </button>
    </div>
  )
}
