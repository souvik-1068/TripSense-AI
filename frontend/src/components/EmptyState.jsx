
import { SearchX } from 'lucide-react'

function EmptyState({
  title = 'No results found',
  description = 'Try changing your search preferences.',
  icon: Icon = SearchX,
  action,
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">

      <div className="rounded-xl bg-slate-100 p-4 text-slate-500">
        <Icon size={32} />
      </div>

      <h3 className="mt-4 font-semibold text-slate-900">
        {title}
      </h3>

      <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-500">
        {description}
      </p>

      {action && (
        <div className="mt-5">
          {action}
        </div>
      )}

    </div>
  )
}

export default EmptyState
