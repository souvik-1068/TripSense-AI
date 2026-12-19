
import {
  MapPin,
  CalendarDays,
  Sun,
  Wallet,
  ArrowRight,
} from 'lucide-react'

import { Link } from 'react-router-dom'

import { pilotDestinations } from '../constants/destinations'

import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

function DestinationCatalogCard({ destination }) {
  const supportsBudget = pilotDestinations.includes(
    destination.destination
  )

  return (
    <article className="flex flex-col rounded-2xl border border-slate-200 bg-white p-5">

      <div className="flex items-start gap-3">
        <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
          <MapPin size={25} />
        </div>

        <div className="min-w-0">
          <h2 className="text-lg font-bold text-slate-900">
            {destination.destination}
          </h2>

          <p className="text-sm text-slate-500">
            {destination.state}
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
          {formatLabel(destination.category)}
        </span>

        {destination.has_osm_data && (
          <span className="rounded-md bg-teal-50 px-2.5 py-1 text-xs font-medium text-teal-700">
            Mapped places
          </span>
        )}
      </div>

      <p className="mt-4 text-sm leading-relaxed text-slate-600">
        {destination.interests}
      </p>

      <div className="mt-5 space-y-4 border-t border-slate-200 pt-5">

        <div className="flex items-center gap-3">
          <Wallet size={19} className="text-teal-700" />

          <div>
            <p className="text-xs text-slate-500">
              Catalog daily budget
            </p>

            <p className="font-semibold text-slate-900">
              {formatCurrency(destination.daily_budget)}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <CalendarDays
            size={19}
            className="text-teal-700"
          />

          <div>
            <p className="text-xs text-slate-500">
              Ideal duration
            </p>

            <p className="text-sm font-medium text-slate-800">
              {destination.ideal_days} days
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <Sun size={19} className="text-teal-700" />

          <div>
            <p className="text-xs text-slate-500">
              Best season
            </p>

            <p className="text-sm font-medium text-slate-800">
              {destination.best_season}
            </p>
          </div>
        </div>

      </div>

      <div className="mt-auto pt-6">
        {supportsBudget ? (
          <Link
            to={`/budget?destination=${encodeURIComponent(
              destination.destination
            )}`}
            className="flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-medium text-white hover:bg-teal-800"
          >
            Estimate budget
            <ArrowRight size={17} />
          </Link>
        ) : (
          <p className="rounded-lg bg-slate-100 p-3 text-xs text-slate-600">
            Detailed budget estimation is not available
            for this destination yet.
          </p>
        )}

        <p className="mt-3 text-xs text-slate-500">
          Illustrative catalog prices.
        </p>
      </div>

    </article>
  )
}

export default DestinationCatalogCard
