
import { useState } from 'react'

import {
  Utensils,
  Coffee,
  Wine,
  MapPin,
} from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApiMutation } from '../hooks/useApiMutation'

import PageHeader from '../components/PageHeader'
import PlaceSearchForm from '../components/PlaceSearchForm'
import PlaceCard from '../components/PlaceCard'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

const categories = [
  {
    key: 'restaurants',
    label: 'Restaurants',
    icon: Utensils,
  },
  {
    key: 'cafes',
    label: 'Cafes',
    icon: Coffee,
  },
  {
    key: 'nightlife',
    label: 'Nightlife',
    icon: Wine,
  },
]

function PlacesExplorer() {
  const [activeCategory, setActiveCategory] =
    useState('restaurants')

  const {
    data,
    loading,
    error,
    execute,
    retry,
  } = useApiMutation(travelApi.recommendPlaces)

  function handleSearch(payload) {
    setActiveCategory('restaurants')
    execute(payload)
  }

  const visibleCategories = categories.filter(
    (category) =>
      category.key !== 'nightlife' ||
      data?.nightlife_requested
  )

  const places = data?.[activeCategory] || []

  const totalResults = visibleCategories.reduce(
    (total, category) =>
      total + (data?.[category.key]?.length || 0),
    0
  )

  const activeLabel = categories.find(
    (category) => category.key === activeCategory
  )?.label

  return (
    <div>
      <PageHeader
        title="Food & Nightlife"
        description="Discover nearby restaurants, cafes and nightlife using your destination, location and food preferences."
      />

      <PlaceSearchForm
        onSubmit={handleSearch}
        loading={loading}
      />

      <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
        Place recommendations use stored OpenStreetMap
        records. Distances are straight-line estimates.
        Cuisine, opening hours and websites may be
        incomplete or outdated. Verify details directly
        before visiting.
      </p>

      <section
        aria-label="Place recommendations"
        aria-busy={loading}
        className="mt-8"
      >
        {loading ? (
          <LoadingSpinner message="Discovering nearby restaurants, cafes and nightlife..." />

        ) : error ? (
          <ErrorMessage
            title="Unable to discover places"
            message={error}
            onRetry={retry}
          />

        ) : data ? (
          !data.coverage_available ? (
            <EmptyState
              icon={MapPin}
              title="Destination coverage unavailable"
              description={
                data.message ||
                'Place discovery is not available for this destination.'
              }
            />

          ) : (
            <>
              <h2 className="text-xl font-bold text-slate-900">
                Discover places in {data.destination}
              </h2>

              <p className="mt-2 text-sm text-slate-500">
                {totalResults} results returned
                {' · '}
                {data.radius_km} km search radius
              </p>

              <div
                role="group"
                aria-label="Place categories"
                className="mt-5 grid gap-3 sm:grid-cols-3"
              >
                {visibleCategories.map((category) => {
                  const Icon = category.icon

                  const selected =
                    activeCategory === category.key

                  const count =
                    data[category.key]?.length || 0

                  return (
                    <button
                      key={category.key}
                      type="button"
                      aria-pressed={selected}
                      onClick={() =>
                        setActiveCategory(category.key)
                      }
                      className={`flex items-center gap-3 rounded-xl border p-4 text-left transition-colors ${
                        selected
                          ? 'border-teal-300 bg-teal-50 text-teal-800'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <Icon size={23} />

                      <div>
                        <p className="text-sm font-semibold">
                          {category.label}
                        </p>

                        <p className="mt-1 text-xs">
                          {count} results
                        </p>
                      </div>
                    </button>
                  )
                })}
              </div>

              <div className="mt-6">
                <h3 className="mb-4 font-semibold text-slate-800">
                  {activeLabel}
                </h3>

                {places.length === 0 ? (
                  <EmptyState
                    title={`No ${activeLabel.toLowerCase()} found`}
                    description="Try increasing your search radius, changing food preferences or disabling strict cuisine matching."
                  />

                ) : (
                  <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                    {places.map((place) => (
                      <PlaceCard
                        key={place.place_id}
                        place={place}
                      />
                    ))}
                  </div>
                )}
              </div>

              {data.message && (
                <p className="mt-5 text-xs leading-relaxed text-slate-500">
                  {data.message}
                </p>
              )}
            </>
          )

        ) : (
          <EmptyState
            icon={Utensils}
            title="Discover local food and nightlife"
            description="Choose a destination and search location to discover nearby restaurants, cafes and nightlife venues."
          />
        )}
      </section>

      <footer className="mt-8 text-xs text-slate-500">
        Place data ©{' '}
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

export default PlacesExplorer
