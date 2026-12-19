
import { LoaderCircle } from 'lucide-react'

function LoadingSpinner({
  message = 'Loading...',
}) {
  return (
    <div
      role="status"
      className="flex flex-col items-center justify-center gap-3 py-12"
    >
      <LoaderCircle
        aria-hidden="true"
        size={32}
        className="animate-spin text-teal-700"
      />

      <p className="text-sm text-slate-500">
        {message}
      </p>
    </div>
  )
}

export default LoadingSpinner
