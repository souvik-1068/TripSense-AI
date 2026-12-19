
import {
  Route,
  MapPin,
  Coffee,
  Clock,
} from 'lucide-react'

import {
  formatDuration,
  formatDistance,
  formatLabel,
} from '../utils/formatters'

import EmptyState from './EmptyState'

const eventIcons = {
  travel: Route,
  visit: MapPin,
  break: Coffee,
}

const eventColors = {
  travel: 'bg-blue-50 text-blue-700',
  visit: 'bg-teal-50 text-teal-700',
  break: 'bg-amber-50 text-amber-700',
}

function ItineraryTimeline({ day }) {
  if (!day) return null

  const timeline = day.timeline || []

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7">
      <h2 className="text-xl font-bold">
        Day {day.day} schedule
      </h2>

      <p className="mt-2 text-sm text-slate-500">
        {day.start_time} – {day.end_time}
        {' · '}
        {day.attraction_count} attractions
      </p>

      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          ['Sightseeing', day.visit_minutes],
          ['Travel', day.travel_minutes],
          ['Breaks', day.break_minutes],
          ['Remaining', day.remaining_minutes],
        ].map(([label, minutes]) => (
          <div key={label} className="rounded-lg bg-slate-50 p-3">
            <p className="text-xs text-slate-500">{label}</p>
            <p className="mt-1 font-semibold">
              {formatDuration(minutes)}
            </p>
          </div>
        ))}
      </div>

      {timeline.length === 0 ? (
        <div className="mt-5">
          <EmptyState
            title="No activities scheduled"
            description="No suitable attractions were allocated to this day."
          />
        </div>
      ) : (
        <ol className="mt-7 space-y-6">
          {timeline.map((event, index) => {
            const Icon = eventIcons[event.event_type] || Clock

            return (
              <li
                key={event.event_number ?? index}
                className="relative flex gap-4"
              >
                {index < timeline.length - 1 && (
                  <div
                    aria-hidden="true"
                    className="absolute left-5 top-10 h-full w-px bg-slate-200"
                  />
                )}

                <div
                  className={`relative z-10 flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${
                    eventColors[event.event_type] ||
                    'bg-slate-100 text-slate-600'
                  }`}
                >
                  <Icon size={20} />
                </div>

                <div className="min-w-0 flex-1 pb-2">
                  <p className="text-xs font-medium text-slate-500">
                    {event.start_time} – {event.end_time}
                  </p>

                  <h3 className="mt-1 break-words font-semibold">
                    {event.title}
                  </h3>

                  <p className="mt-1 text-sm text-slate-600">
                    {formatLabel(event.event_type)}
                    {' · '}
                    {formatDuration(event.duration_minutes)}
                  </p>

                  {event.event_type === 'travel' && (
                    <p className="mt-1 text-xs text-slate-500">
                      {formatLabel(event.transport_mode)}
                      {' · '}
                      {formatDistance(event.geographic_distance_km)}
                      {' · Estimated travel'}
                    </p>
                  )}

                  {event.event_type === 'visit' && (
                    <p className="mt-1 text-xs text-slate-500">
                      Stop {event.visit_order}
                      {' · '}
                      {formatLabel(event.category)}
                      {' · Estimated visit duration'}
                    </p>
                  )}

                  {event.event_type === 'break' && (
                    <p className="mt-1 text-xs text-slate-500">
                      {event.location}
                    </p>
                  )}
                </div>
              </li>
            )
          })}
        </ol>
      )}

      <p className="mt-5 text-xs text-slate-500">
        Schedule times are heuristic estimates, not confirmed
        attraction opening hours or transportation schedules.
      </p>
    </section>
  )
}

export default ItineraryTimeline
