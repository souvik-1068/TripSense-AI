
import { useState } from 'react'
import { Calculator, LoaderCircle } from 'lucide-react'

import { pilotDestinations } from '../constants/destinations'

import {
  travelStyles,
  transportModes,
} from '../constants/travelOptions'

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900'

function BudgetForm({
  initialDestination,
  onSubmit,
  loading,
}) {
  const [form, setForm] = useState({
    destination: pilotDestinations.includes(
      initialDestination
    )
      ? initialDestination
      : 'Goa',
    days: 4,
    travelers: 2,
    travel_style: 'budget',
    transport_mode: 'public',
    nightlife_outings: 0,
    intercity_cost: 0,
    buffer_percent: 10,
    total_budget: '',
  })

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

    const payload = {
      ...form,
      total_budget:
        form.total_budget === ''
          ? null
          : form.total_budget,
    }

    onSubmit(payload)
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
      label: 'Your total budget (₹, optional)',
      min: 1,
      step: 0.01,
      required: false,
    },
  ]

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"
    >
      <h2 className="text-lg font-semibold text-slate-900">
        Trip cost preferences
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

          <label className="block text-sm font-medium text-slate-700">
            Local transportation

            <select
              name="transport_mode"
              value={form.transport_mode}
              onChange={handleChange}
              className={inputClass}
            >
              {transportModes.map((mode) => (
                <option
                  key={mode.value}
                  value={mode.value}
                >
                  {mode.label}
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

        <p className="text-xs leading-relaxed text-slate-500">
          Intercity travel cost and total budget refer to
          the combined amount for all travelers. Leave
          total budget empty if you only want a cost estimate.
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
            ? 'Calculating expenses...'
            : 'Estimate trip cost'}
        </button>
      </fieldset>
    </form>
  )
}

export default BudgetForm
