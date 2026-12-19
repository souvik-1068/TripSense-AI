
import { useState } from 'react'
import { CalendarDays } from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApiMutation } from '../hooks/useApiMutation'
import { formatLabel } from '../utils/formatters'

import PageHeader from '../components/PageHeader'
import ItineraryForm from '../components/ItineraryForm'
import ItinerarySummary from '../components/ItinerarySummary'
import ItineraryTimeline from '../components/ItineraryTimeline'
import ItineraryMap from '../components/ItineraryMap'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

function ItineraryPlanner() {
  const [activeDay, setActiveDay] = useState(1)

  const {
    data,
    loading,
    error,
    execute,
    retry,
  } = useApiMutation(travelApi.generateItinerary)

  function handleGenerate(payload) {
    setActiveDay(1)
    execute(payload)
  }

  const schedules = data?.daily_schedules || []

  const selectedDay =
    schedules.find((day) => day.day === activeDay) ||
    schedules[0]

  const unscheduled = data?.unscheduled_attractions || []

  return (
    <div>
      <PageHeader
        title="Itinerary Planner"
        description="Generate personalized daily sightseeing schedules with optimized attraction visit order."
      />

      <ItineraryForm
        onSubmit={handleGenerate}
        loading={loading}
      />

      <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
        Itineraries use stored OpenStreetMap attractions,
        estimated visit durations and heuristic travel times.
        Opening hours, entry fees and live traffic are not verified.
      </p>

      <section
        aria-label="Generated itinerary"
        aria-busy={loading}
        className="mt-8"
      >
        {loading ? (
          <LoadingSpinner message="Optimizing your daily travel itinerary..." />

        ) : error ? (
          <ErrorMessage
            title="Unable to generate itinerary"
            message={error}
            onRetry={retry}
          />

        ) : data ? (
          <div className="space-y-6">

            <div>
              <h2 className="text-2xl font-bold text-slate-900">
                Your {data.destination} itinerary
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                {data.request?.days} days
                {' · '}
                {formatLabel(data.request?.transport_mode)}
                {' · '}
                {data.request?.daily_hours} hours per day
              </p>

              <div
                role="status"
                className={`mt-4 rounded-lg p-4 text-sm ${
                  data.status === 'success'
                    ? 'bg-teal-50 text-teal-800'
                    : 'bg-amber-50 text-amber-900'
                }`}
              >
                <p className="font-semibold">
                  {formatLabel(data.status)}
                </p>

                <p className="mt-1">{data.message}</p>
              </div>
            </div>

            <ItinerarySummary summary={data.summary} />

            {schedules.length > 0 ? (
              <>
                <div
                  role="group"
                  aria-label="Select itinerary day"
                  className="flex flex-wrap gap-2"
                >
                  {schedules.map((day) => (
                    <button
                      key={day.day}
                      type="button"
                      aria-pressed={selectedDay?.day === day.day}
                      onClick={() => setActiveDay(day.day)}
                      className={`rounded-lg border px-4 py-2.5 text-sm font-medium ${
                        selectedDay?.day === day.day
                          ? 'border-teal-700 bg-teal-700 text-white'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      Day {day.day}
                    </button>
                  ))}
                </div>

                <ItineraryMap
                  key={selectedDay.day}
                  day={selectedDay}
                  request={data.request}
                />

                <ItineraryTimeline day={selectedDay} />
              </>
            ) : (
              <EmptyState
                title="No daily schedule available"
                description={
                  data.message ||
                  'Try adjusting your travel preferences.'
                }
              />
            )}

            {unscheduled.length > 0 && (
              <details className="rounded-xl border border-slate-200 bg-white p-5">
                <summary className="cursor-pointer font-semibold">
                  Unscheduled attractions ({unscheduled.length})
                </summary>

                <p className="mt-3 text-sm text-slate-500">
                  These candidates were not allocated to the
                  generated schedule.
                </p>

                <div className="mt-4 max-h-80 space-y-3 overflow-y-auto">
                  {unscheduled.map((place, index) => (
                    <div
                      key={place.place_id ?? index}
                      className="rounded-lg bg-slate-50 p-3"
                    >
                      <p className="break-words text-sm font-medium">
                        {place.name ||
                          place.title ||
                          'Unnamed attraction'}
                      </p>

                      {place.category && (
                        <p className="mt-1 text-xs text-slate-500">
                          {formatLabel(place.category)}
                        </p>
                      )}

                      {place.reason && (
                        <p className="mt-1 text-xs text-slate-500">
                          {formatLabel(place.reason)}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </details>
            )}

            {data.methodology && (
              <details className="rounded-xl border border-slate-200 bg-white p-5">
                <summary className="cursor-pointer font-semibold">
                  Optimization methodology
                </summary>

                <dl className="mt-4 space-y-3 text-sm">
                  {[
                    ['Allocation method', data.methodology.allocation_method],
                    ['Route algorithm', data.methodology.route_algorithm],
                    ['Route objective', data.methodology.route_objective],
                    ['Distance type', data.methodology.distance_type],
                    ['Travel time status', data.methodology.travel_time_status],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <dt className="text-slate-500">{label}</dt>
                      <dd className="mt-1 font-medium">
                        {formatLabel(value)}
                      </dd>
                    </div>
                  ))}

                  <div>
                    <dt className="text-slate-500">
                      Global optimality guaranteed
                    </dt>
                    <dd className="mt-1 font-medium">
                      {data.methodology.optimality_guaranteed
                        ? 'Yes'
                        : 'No'}
                    </dd>
                  </div>
                </dl>
              </details>
            )}

            {data.limitations?.length > 0 && (
              <div className="rounded-xl border border-slate-200 bg-white p-5">
                <h3 className="font-semibold">
                  Planning limitations
                </h3>

                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
                  {data.limitations.map((limitation, index) => (
                    <li key={index}>{limitation}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

        ) : (
          <EmptyState
            icon={CalendarDays}
            title="Plan your daily adventure"
            description="Enter your destination and travel preferences to generate a personalized multi-day itinerary."
          />
        )}
      </section>

      <footer className="mt-8 text-xs text-slate-500">
        Attraction data ©{' '}
        <a
          href="https://www.openstreetmap.org/copyright"
          target="_blank"
          rel="noopener noreferrer"
          className="text-teal-700 underline"
        >
          OpenStreetMap contributors
        </a>
        . Available under the Open Database License.
      </footer>
    </div>
  )
}

export default ItineraryPlanner
