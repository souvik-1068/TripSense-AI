
import {
  AlertCircle,
  RefreshCw,
} from 'lucide-react'

function ErrorMessage({
  title = 'Something went wrong',
  message,
  onRetry,
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-red-200 bg-red-50 p-5"
    >
      <div className="flex items-start gap-3">

        <AlertCircle
          size={22}
          className="mt-0.5 shrink-0 text-red-600"
        />

        <div className="min-w-0">

          <h3 className="font-semibold text-red-900">
            {title}
          </h3>

          <p className="mt-1 break-words text-sm leading-relaxed text-red-700">
            {message}
          </p>

          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-4 inline-flex items-center gap-2 rounded-lg border border-red-200 bg-white px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-100"
            >
              <RefreshCw size={16} />
              Try again
            </button>
          )}

        </div>
      </div>
    </div>
  )
}

export default ErrorMessage
