
import {
  Bike,
  Car,
  Bus,
  TrainFront,
  MapPin,
  Route,
  Clock,
  Globe,
  ExternalLink,
} from 'lucide-react'

import {
  formatDistance,
  formatDuration,
  formatLabel,
} from '../utils/formatters'

const categoryIcons = {
  motorcycle_rental: Bike,
  bicycle_rental: Bike,
  car_rental: Car,
  bus_stop: Bus,
  bus_station: Bus,
  station: TrainFront,
  taxi: Car,
}

function getSafeWebsite(value) {
  if (typeof value !== 'string' || !value.trim()) {
    return null
  }

  try {
    const url = new URL(value.trim())

    if (
      url.protocol === 'https:' ||
      url.protocol === 'http:'
    ) {
      return url.href
    }
  } catch {
    return null
  }

  return null
}

function TransportCard({ place }) {
  const Icon =
    categoryIcons[place.category] || MapPin

  const route = place.route
  const website = getSafeWebsite(place.website)

  const hasCoordinates =
    Number.isFinite(place.latitude) &&
    Number.isFinite(place.longitude)

  const mapUrl = hasCoordinates
    ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
        `${place.latitude},${place.longitude}`
      )}`
    : null

  return (
    <article className="flex min-w-0 flex-col rounded-xl border border-slate-200 bg-white p-5">

      <div className="flex items-start gap-3">
        <div className="shrink-0 rounded-xl bg-teal-50 p-3 text-teal-700">
          <Icon size={25} />
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="break-words text-lg font-semibold text-slate-900">
            {place.display_name ||
              place.name ||
              'Unnamed transport location'}
          </h3>

          <p className="mt-1 text-sm text-slate-500">
            {place.category_label ||
              formatLabel(place.category)}
          </p>

          {place.name_is_generated && (
            <p className="mt-1 text-xs text-slate-500">
              Descriptive label — original name unavailable
            </p>
          )}
        </div>
      </div>

      <div className="mt-5 rounded-lg bg-slate-50 p-4">
        <div className="flex items-center gap-2 text-sm text-slate-500">
          <MapPin size={17} />
          Straight-line distance
        </div>

        <p className="mt-2 text-xl font-bold text-slate-900">
          {formatDistance(place.distance_km)}
        </p>
      </div>

      {route && (
        <div className="mt-4">

          {route.routing_available ? (
            <div className="rounded-lg border border-teal-200 bg-teal-50 p-4">

              <div className="flex items-center gap-2 text-sm font-semibold text-teal-800">
                <Route size={18} />
                Estimated driving route
              </div>

              <div className="mt-3 grid grid-cols-2 gap-3">
                <div>
                  <p className="text-xs text-slate-600">
                    Road distance
                  </p>

                  <p className="mt-1 font-semibold text-slate-900">
                    {formatDistance(route.road_distance_km)}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-600">
                    Driving duration
                  </p>

                  <p className="mt-1 font-semibold text-slate-900">
                    {formatDuration(
                      route.driving_duration_minutes
                    )}
                  </p>
                </div>
              </div>

              <p className="mt-3 text-xs text-slate-500">
                Source: {route.source || 'Routing service'}
                {route.cached ? ' · Cached result' : ''}
                . Does not include live traffic.
              </p>
            </div>

          ) : (
            <div className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">
              Road routing is unavailable. Only
              straight-line distance is available.
            </div>
          )}

        </div>
      )}

      <div className="mt-4 flex items-start gap-2">
        <Clock
          size={17}
          className="mt-0.5 shrink-0 text-slate-400"
        />

        <div className="min-w-0">
          <p className="text-xs text-slate-500">
            Recorded opening hours
          </p>

          <p className="mt-1 break-words text-sm text-slate-700">
            {place.opening_hours || 'Not available'}
          </p>
        </div>
      </div>

      <div className="mt-auto pt-5">
        <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-4">

          {mapUrl && (
            <a
              href={mapUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-teal-200 px-3 py-2 text-xs font-medium text-teal-700 hover:bg-teal-50"
            >
              <MapPin size={15} />
              View on map
              <ExternalLink size={12} />
            </a>
          )}

          {website && (
            <a
              href={website}
              target="_blank"
              rel="noopener noreferrer"
              className="flex flex-1 items-center justify-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <Globe size={15} />
              Website
              <ExternalLink size={12} />
            </a>
          )}

        </div>

        <p className="mt-3 text-xs leading-relaxed text-slate-500">
          OpenStreetMap record. Verify service availability,
          rental prices and operating hours directly.
        </p>
      </div>

    </article>
  )
}

export default TransportCard
