
import {
  CalendarDays,
  MapPin,
  Clock,
  Route,
  Coffee,
  ChartNoAxesColumn,
} from 'lucide-react'

import {
  formatDuration,
  formatDistance,
} from '../utils/formatters'

function ItinerarySummary({ summary }) {
  if (!summary) return null

  const metrics = [
    {
      label: 'Scheduled days',
      value: `${summary.scheduled_days} / ${summary.requested_days}`,
      icon: CalendarDays,
    },
    {
      label: 'Scheduled attractions',
      value: summary.scheduled_count,
      icon: MapPin,
    },
    {
      label: 'Total sightseeing time',
      value: formatDuration(summary.total_visit_minutes),
      icon: Clock,
    },
    {
      label: 'Estimated travel time',
      value: formatDuration(summary.total_travel_minutes),
      icon: Route,
    },
    {
      label: 'Total break time',
      value: formatDuration(summary.total_break_minutes),
      icon: Coffee,
    },
    {
      label: 'Time utilization',
      value: Number.isFinite(summary.utilization_percentage)
        ? `${summary.utilization_percentage.toFixed(1)}%`
        : '—',
      icon: ChartNoAxesColumn,
    },
  ]

  return (
    <section aria-label="Itinerary summary">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {metrics.map((metric) => {
          const Icon = metric.icon

          return (
            <article
              key={metric.label}
              className="rounded-xl border border-slate-200 bg-white p-5"
            >
              <Icon size={23} className="text-teal-700" />

              <p className="mt-3 text-sm text-slate-500">
                {metric.label}
              </p>

              <p className="mt-1 text-2xl font-bold text-slate-900">
                {metric.value}
              </p>
            </article>
          )
        })}
      </div>

      <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-600">
        Total geographic distance:{' '}
        <strong>
          {formatDistance(summary.total_geographic_distance_km)}
        </strong>

        {' · '}

        Unscheduled candidates:{' '}
        <strong>{summary.unscheduled_count}</strong>
      </div>
    </section>
  )
}

export default ItinerarySummary
