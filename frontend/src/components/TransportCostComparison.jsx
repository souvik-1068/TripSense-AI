
import { useState } from 'react'

import {
  Bike,
  Bus,
  Car,
  Calculator,
  LoaderCircle,
} from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApiMutation } from '../hooks/useApiMutation'

import { pilotDestinations } from '../constants/destinations'
import { travelStyles } from '../constants/travelOptions'

import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

import LoadingSpinner from './LoadingSpinner'
import ErrorMessage from './ErrorMessage'
import EmptyState from './EmptyState'

const modeIcons = {
  scooty: Bike,
  public: Bus,
  taxi: Car,
}

const modeLabels = {
  scooty: 'Scooty / Motorcycle',
  public: 'Public transport',
  taxi: 'Taxi',
}

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900'

function TransportCostComparison() {
  const [form, setForm] = useState({
    destination: 'Goa',
    days: 4,
    travelers: 2,
    travel_style: 'budget',
    nightlife_outings: 0,
    intercity_cost: 0,
    buffer_percent: 10,
    total_budget: '',
  })

  const {
    data,
    loading,
    error,
    execute,
    retry,
  } = useApiMutation(travelApi.compareTransport)

  function handleChange(event) {
    const { name, value, type } = event.target

    setForm((previous) => {
      const next = {
        ...previous,
        [name]:
          type === 'number' && value !== ''
            ? Number(value)
            : value,
      }

      if (
        name === 'days' &&
        next.days !== '' &&
        next.nightlife_outings > next.days
      ) {
        next.nightlife_outings = next.days
      }

      return next
    })
  }

  function handleSubmit(event) {
    event.preventDefault()

    execute({
      ...form,
      total_budget:
        form.total_budget === ''
          ? null
          : form.total_budget,
    })
  }

  const numberFields = [
    {
      name: 'days',
      label: 'Trip duration (days)',
      min: 1,
      max: 14,
    },
    {
      name: 'travelers',
      label: 'Number of travelers',
      min: 1,
      max: 20,
    },
    {
      name: 'nightlife_outings',
      label: 'Nightlife outings',
      min: 0,
      max: form.days || 14,
    },
    {
      name: 'intercity_cost',
      label: 'Intercity travel cost (₹)',
      min: 0,
      step: 0.01,
    },
    {
      name: 'buffer_percent',
      label: 'Emergency buffer (%)',
      min: 0,
      max: 100,
      step: 0.1,
    },
    {
      name: 'total_budget',
      label: 'Total budget (₹, optional)',
      min: 1,
      step: 0.01,
      required: false,
    },
  ]

  const comparisons = data?.comparisons || []

  const maximumTransportCost = Math.max(
    1,
    ...comparisons.map(
      (item) => item.local_transport_cost
    )
  )

  return (
    <div>

      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"
      >
        <h2 className="text-lg font-semibold text-slate-900">
          Compare transportation expenses
        </h2>

        <fieldset
          disabled={loading}
          className="mt-5 space-y-5 disabled:opacity-70"
        >
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">

            <label className="block text-sm font-medium text-slate-700">
              Destination

              <select
                name="destination"
                value={form.destination}
                onChange={handleChange}
                className={inputClass}
              >
                {pilotDestinations.map((destination) => (
                  <option
                    key={destination}
                    value={destination}
                  >
                    {destination}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-sm font-medium text-slate-700">
              Travel style

              <select
                name="travel_style"
                value={form.travel_style}
                onChange={handleChange}
                className={inputClass}
              >
                {travelStyles.map((style) => (
                  <option
                    key={style.value}
                    value={style.value}
                  >
                    {style.label}
                  </option>
                ))}
              </select>
            </label>

            {numberFields.map((field) => (
              <label
                key={field.name}
                className="block text-sm font-medium text-slate-700"
              >
                {field.label}

                <input
                  type="number"
                  name={field.name}
                  value={form[field.name]}
                  min={field.min}
                  max={field.max}
                  step={field.step || 1}
                  required={field.required !== false}
                  onChange={handleChange}
                  className={inputClass}
                />
              </label>
            ))}

          </div>

          <p className="text-xs text-slate-500">
            All budget amounts refer to the combined
            expenses for all travelers.
          </p>

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-teal-700 px-5 py-3 font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
          >
            {loading ? (
              <LoaderCircle
                size={20}
                className="animate-spin"
              />
            ) : (
              <Calculator size={20} />
            )}

            {loading
              ? 'Comparing expenses...'
              : 'Compare transportation costs'}
          </button>

        </fieldset>
      </form>

      <section
        aria-label="Transportation cost comparison results"
        aria-busy={loading}
        className="mt-8"
      >
        {loading ? (
          <LoadingSpinner message="Comparing transportation expenses..." />

        ) : error ? (
          <ErrorMessage
            title="Unable to compare costs"
            message={error}
            onRetry={retry}
          />

        ) : data ? (
          <>
            <h2 className="text-xl font-bold text-slate-900">
              Transportation costs in {data.destination}
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              {data.days} days · {data.travelers} travelers
            </p>

            {comparisons.length === 0 ? (
              <EmptyState
                title="No comparisons available"
                description="Try another destination or trip preference."
              />

            ) : (
              <div className="mt-5 space-y-4">
                {comparisons.map((item) => {
                  const Icon =
                    modeIcons[item.transport_mode] || Car

                  const isLowest =
                    item.transport_mode ===
                    data.lowest_estimated_cost_mode

                  return (
                    <article
                      key={item.transport_mode}
                      className="rounded-xl border border-slate-200 bg-white p-5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-3">

                        <div className="flex items-center gap-3">
                          <div className="rounded-lg bg-teal-50 p-3 text-teal-700">
                            <Icon size={23} />
                          </div>

                          <h3 className="font-semibold text-slate-900">
                            {modeLabels[item.transport_mode] ||
                              formatLabel(item.transport_mode)}
                          </h3>
                        </div>

                        {isLowest && (
                          <span className="rounded-full bg-green-50 px-3 py-1.5 text-xs font-medium text-green-700">
                            Lowest estimated cost
                          </span>
                        )}

                      </div>

                      <div className="mt-5 grid gap-4 sm:grid-cols-3">
                        <div>
                          <p className="text-xs text-slate-500">
                            Local transportation
                          </p>

                          <p className="mt-1 text-xl font-bold text-slate-900">
                            {formatCurrency(
                              item.local_transport_cost
                            )}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Total trip cost
                          </p>

                          <p className="mt-1 text-xl font-bold text-slate-900">
                            {formatCurrency(
                              item.total_trip_cost
                            )}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Cost per person
                          </p>

                          <p className="mt-1 text-lg font-semibold text-slate-800">
                            {formatCurrency(
                              item.cost_per_person
                            )}
                          </p>
                        </div>
                      </div>

                      <div className="mt-5">
                        <p className="mb-2 text-xs text-slate-500">
                          Relative local transport cost
                        </p>

                        <div
                          aria-hidden="true"
                          className="h-2.5 overflow-hidden rounded-full bg-slate-100"
                        >
                          <div
                            className="h-full rounded-full bg-teal-600"
                            style={{
                              width: `${
                                item.local_transport_cost /
                                maximumTransportCost * 100
                              }%`,
                            }}
                          />
                        </div>
                      </div>

                      {item.within_budget != null && (
                        <p
                          className={`mt-4 text-sm font-medium ${
                            item.within_budget
                              ? 'text-green-700'
                              : 'text-red-700'
                          }`}
                        >
                          {item.within_budget
                            ? 'Total trip is within budget'
                            : 'Total trip exceeds budget'}
                        </p>
                      )}

                    </article>
                  )
                })}
              </div>
            )}

            <p className="mt-5 text-sm leading-relaxed text-slate-500">
              {data.message ||
                'These are illustrative estimates, not live rental or transport prices.'}
            </p>
          </>

        ) : (
          <EmptyState
            icon={Calculator}
            title="Compare your transportation options"
            description="Enter your trip preferences to compare scooty, public transport and taxi expenses."
          />
        )}
      </section>
    </div>
  )
}

export default TransportCostComparison
