import { travelApi } from '../api/travelApi'
import { useApi } from '../hooks/useApi'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import { formatNumber } from '../utils/formatters'
import {
  ArrowRight,
  Compass,
  MapPin,
  Layers,
  Route,
} from 'lucide-react'

import { Link } from 'react-router-dom'

import PageHeader from '../components/PageHeader'
import { navigation } from '../constants/navigation'

const projectStats = [
  {
    label: 'Catalog destinations',
    value: '20',
    icon: MapPin,
  },
  {
    label: 'Pilot destinations',
    value: '5',
    icon: Layers,
  },
  {
    label: 'Planning duration',
    value: '14 days',
    icon: Route,
  },
]


function Dashboard() {
  const {
    data,
    loading,
    error,
    refetch,
  } = useApi(travelApi.getDestinations)

  const destinations = data?.destinations || []

  const projectStats = [
    {
      label: 'Catalog destinations',
      value: formatNumber(data?.result_count),
      icon: MapPin,
    },
    {
      label: 'Mapped destinations',
      value: data
        ? formatNumber(
            destinations.filter(
              (destination) => destination.has_osm_data
            ).length
          )
        : '—',
      icon: Layers,
    },
    {
      label: 'Maximum planning duration',
      value: '14 days',
      icon: Route,
    },
  ]

  return (

    <div>

      <PageHeader
        title="Dashboard"
        description="Your personalized travel planning workspace."
      />

      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-teal-700 to-teal-950 p-6 text-white sm:p-10">

        <Compass
          aria-hidden="true"
          className="pointer-events-none absolute -right-12 -top-12 h-72 w-72 opacity-10"
        />

        <div className="relative max-w-2xl">

          <p className="text-xs font-semibold uppercase tracking-widest text-teal-200">
            Your next adventure
          </p>

          <h2 className="mt-4 text-3xl font-bold sm:text-5xl">
            Where to next?
          </h2>

          <p className="mt-4 max-w-xl leading-relaxed text-teal-100">
            Discover destinations that match your interests,
            plan within your budget, and make the most of
            every day of your journey.
          </p>

          <Link
            to="/plan"
            className="mt-7 inline-flex items-center gap-2 rounded-lg bg-white px-5 py-3 text-sm font-semibold text-teal-800 transition-colors hover:bg-teal-50"
          >
            Plan my trip
            <ArrowRight size={18} />
          </Link>

        </div>

      </section>

      
<section
  aria-label="Project coverage"
  className="mt-6"
>
  {loading ? (
    <LoadingSpinner message="Loading destination coverage..." />
  ) : error ? (
    <ErrorMessage
      title="Unable to load destination coverage"
      message={error}
      onRetry={refetch}
    />
  ) : (
    <div className="grid gap-4 sm:grid-cols-3">

      {projectStats.map((stat) => {
        const Icon = stat.icon

        return (
          <div
            key={stat.label}
            className="flex items-center gap-4 rounded-xl border border-slate-200 bg-white p-5"
          >
            <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
              <Icon size={24} />
            </div>

            <div>
              <p className="text-2xl font-bold text-slate-900">
                {stat.value}
              </p>

              <p className="mt-1 text-xs text-slate-500">
                {stat.label}
              </p>
            </div>
          </div>
        )
      })}

    </div>
  )}
</section>


      <section className="mt-9">

        <h2 className="text-xl font-bold text-slate-900">
          Explore your workspace
        </h2>

        <p className="mt-1 text-sm text-slate-500">
          Everything you need to organize your next trip.
        </p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

          {navigation
            .filter((item) => item.path !== '/')
            .map((item) => {
              const Icon = item.icon

              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className="group rounded-xl border border-slate-200 bg-white p-6 transition-all hover:border-teal-300 hover:shadow-md"
                >
                  <div className="flex items-center justify-between">

                    <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
                      <Icon size={24} />
                    </div>

                    <ArrowRight
                      size={19}
                      className="text-slate-400 transition-colors group-hover:text-teal-700"
                    />

                  </div>

                  <h3 className="mt-5 font-semibold text-slate-900">
                    {item.label}
                  </h3>

                  <p className="mt-2 text-sm leading-relaxed text-slate-500">
                    {item.description}
                  </p>

                </Link>
              )
            })}

        </div>

      </section>

      <div className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
        Detailed travel services currently focus on Puri, Goa,
        Jaipur, Manali and Darjeeling. Travel prices are
        illustrative estimates, and mapped place coverage
        may be incomplete.
      </div>

    </div>
  )
}

export default Dashboard
