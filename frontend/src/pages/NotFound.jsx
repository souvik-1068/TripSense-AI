
import { MapPinOff, ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'

function NotFound() {
  return (
    <section className="flex min-h-[65vh] flex-col items-center justify-center px-4 text-center">

      <div className="rounded-2xl bg-teal-50 p-5 text-teal-700">
        <MapPinOff size={42} />
      </div>

      <p className="mt-6 text-6xl font-bold text-slate-900">
        404
      </p>

      <h1 className="mt-3 text-2xl font-semibold text-slate-800">
        Looks like we took a wrong turn.
      </h1>

      <p className="mt-3 text-sm text-slate-500">
        The page you are looking for does not exist.
      </p>

      <Link
        to="/"
        className="mt-7 inline-flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-3 text-sm font-medium text-white hover:bg-teal-800"
      >
        <ArrowLeft size={18} />
        Back to dashboard
      </Link>

    </section>
  )
}

export default NotFound
