
import {
  RefreshCw,
  Wifi,
  WifiOff,
} from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApi } from '../hooks/useApi'

function BackendStatus() {
  const {
    data,
    loading,
    error,
    refetch,
  } = useApi(travelApi.getHealth)

  const isOnline =
    !error && data?.status === 'healthy'

  const StatusIcon = isOnline ? Wifi : WifiOff

  return (
    <div className="flex items-center gap-2">

      <div
        role="status"
        className={`
          flex items-center gap-2 rounded-full
          px-3 py-1.5 text-xs font-medium
          ${loading
            ? 'bg-slate-100 text-slate-600'
            : isOnline
              ? 'bg-green-50 text-green-700'
              : 'bg-red-50 text-red-700'}
        `}
      >
        {loading ? (
          <RefreshCw
            size={14}
            className="animate-spin"
          />
        ) : (
          <StatusIcon size={14} />
        )}

        <span>
          {loading
            ? 'Connecting'
            : isOnline
              ? 'API Online'
              : 'API Offline'}
        </span>

      </div>

      <button
        type="button"
        aria-label="Refresh backend status"
        title="Refresh backend status"
        onClick={refetch}
        disabled={loading}
        className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 disabled:opacity-50"
      >
        <RefreshCw size={15} />
      </button>

    </div>
  )
}

export default BackendStatus
