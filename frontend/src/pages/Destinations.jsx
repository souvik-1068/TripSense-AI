
import { useState } from 'react'
import { Search, SlidersHorizontal } from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApi } from '../hooks/useApi'

import PageHeader from '../components/PageHeader'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import DestinationCatalogCard from '../components/DestinationCatalogCard'

import { formatLabel } from '../utils/formatters'

const inputClass =
  'w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900'

function Destinations() {
  const {
    data,
    loading,
    error,
    refetch,
  } = useApi(travelApi.getDestinations)

  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('all')
  const [mappedOnly, setMappedOnly] = useState(false)
  const [sortBy, setSortBy] = useState('name')

  const destinations = data?.destinations || []

  const categories = [
    ...new Set(
      destinations.map((item) => item.category)
    ),
  ].sort()

  const query = search.trim().toLowerCase()

  const filteredDestinations = destinations
    .filter((item) => {
      const searchableText = [
        item.destination,
        item.state,
        item.category,
        item.interests,
      ].join(' ').toLowerCase()

      const matchesSearch =
        searchableText.includes(query)

      const matchesCategory =
        category === 'all' ||
        item.category === category

      const matchesCoverage =
        !mappedOnly || item.has_osm_data

      return (
        matchesSearch &&
        matchesCategory &&
        matchesCoverage
      )
    })
    .sort((first, second) => {
      if (sortBy === 'budget-low') {
        return first.daily_budget - second.daily_budget
      }

      if (sortBy === 'budget-high') {
        return second.daily_budget - first.daily_budget
      }

      if (sortBy === 'duration') {
        return first.ideal_days - second.ideal_days
      }

      return first.destination.localeCompare(
        second.destination
      )
    })

  function resetFilters() {
    setSearch('')
    setCategory('all')
    setMappedOnly(false)
    setSortBy('name')
  }

  return (
    <div>
      <PageHeader
        title="Explore Destinations"
        description="Browse the destination catalog and discover places that match your travel interests."
      />

      {loading ? (
        <LoadingSpinner message="Loading destinations..." />

      ) : error ? (
        <ErrorMessage
          title="Unable to load destinations"
          message={error}
          onRetry={refetch}
        />

      ) : (
        <>
          <section className="rounded-xl border border-slate-200 bg-white p-5">

            <div className="flex items-center gap-2">
              <SlidersHorizontal
                size={19}
                className="text-teal-700"
              />

              <h2 className="font-semibold text-slate-900">
                Search and filters
              </h2>
            </div>

            <div className="mt-4 grid gap-4 md:grid-cols-3">

              <label className="block">
                <span className="text-sm font-medium text-slate-700">
                  Search destinations
                </span>

                <div className="relative mt-2">
                  <Search
                    size={18}
                    className="absolute left-3 top-3 text-slate-400"
                  />

                  <input
                    type="search"
                    value={search}
                    onChange={(event) =>
                      setSearch(event.target.value)
                    }
                    placeholder="Name, state or interest"
                    className={`${inputClass} pl-10`}
                  />
                </div>
              </label>

              <label className="block">
                <span className="text-sm font-medium text-slate-700">
                  Category
                </span>

                <select
                  value={category}
                  onChange={(event) =>
                    setCategory(event.target.value)
                  }
                  className={`${inputClass} mt-2`}
                >
                  <option value="all">
                    All categories
                  </option>

                  {categories.map((item) => (
                    <option key={item} value={item}>
                      {formatLabel(item)}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block">
                <span className="text-sm font-medium text-slate-700">
                  Sort by
                </span>

                <select
                  value={sortBy}
                  onChange={(event) =>
                    setSortBy(event.target.value)
                  }
                  className={`${inputClass} mt-2`}
                >
                  <option value="name">Name (A–Z)</option>

                  <option value="budget-low">
                    Budget: Low to high
                  </option>

                  <option value="budget-high">
                    Budget: High to low
                  </option>

                  <option value="duration">
                    Shortest ideal duration
                  </option>
                </select>
              </label>

            </div>

            <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="checkbox"
                  checked={mappedOnly}
                  onChange={(event) =>
                    setMappedOnly(event.target.checked)
                  }
                  className="h-4 w-4 accent-teal-700"
                />

                Show only mapped destinations
              </label>

              <button
                type="button"
                onClick={resetFilters}
                className="text-sm font-medium text-teal-700 hover:underline"
              >
                Reset filters
              </button>
            </div>

          </section>

          <p
            aria-live="polite"
            className="my-5 text-sm text-slate-500"
          >
            Showing {filteredDestinations.length} of{' '}
            {destinations.length} destinations
          </p>

          {filteredDestinations.length === 0 ? (
            <EmptyState
              title="No matching destinations"
              description="Try another search term or reset your filters."
              action={
                <button
                  type="button"
                  onClick={resetFilters}
                  className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white"
                >
                  Reset filters
                </button>
              }
            />

          ) : (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
              {filteredDestinations.map((destination) => (
                <DestinationCatalogCard
                  key={destination.destination}
                  destination={destination}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default Destinations
