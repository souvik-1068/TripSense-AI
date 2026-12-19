
import {
  Utensils,
  Coffee,
  Wine,
  MapPin,
  Clock,
  Globe,
  ExternalLink,
} from 'lucide-react'

import {
  formatDistance,
  formatLabel,
} from '../utils/formatters'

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

function PlaceCard({ place }) {
  const category = place.category

  const Icon =
    category === 'cafe'
      ? Coffee
      : ['bar', 'pub', 'nightclub'].includes(category)
        ? Wine
        : Utensils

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
          <Icon size={24} />
        </div>

        <div className="min-w-0 flex-1">
          <h3 className="break-words text-lg font-semibold text-slate-900">
            {place.name || 'Unnamed place'}
          </h3>

          <p className="mt-1 text-sm text-slate-500">
            {formatLabel(category)}
          </p>
        </div>
      </div>

      <div className="mt-4 space-y-3 text-sm">

        <div className="flex items-center gap-2 text-teal-700">
          <MapPin size={17} />

          <span className="font-medium">
            {formatDistance(place.distance_km)}
          </span>

          <span className="text-xs text-slate-500">
            straight-line distance
          </span>
        </div>

        <div className="flex items-start gap-2">
          <Utensils
            size={17}
            className="mt-0.5 shrink-0 text-slate-400"
          />

          <div className="min-w-0">
            <p className="text-xs text-slate-500">
              Recorded cuisine
            </p>

            <p className="mt-1 break-words text-slate-700">
              {place.cuisine
                ? place.cuisine.replace(/;/g, ', ')
                : 'Not available'}
            </p>
          </div>
        </div>

        <div className="flex items-start gap-2">
          <Clock
            size={17}
            className="mt-0.5 shrink-0 text-slate-400"
          />

          <div className="min-w-0">
            <p className="text-xs text-slate-500">
              Recorded opening hours
            </p>

            <p className="mt-1 break-words text-slate-700">
              {place.opening_hours || 'Not available'}
            </p>
          </div>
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
          Source: OpenStreetMap. Details may be
          incomplete or outdated.
        </p>
      </div>

    </article>
  )
}

export default PlaceCard
