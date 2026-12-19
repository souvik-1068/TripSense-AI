
import { useState } from 'react'
import { Search, LoaderCircle } from 'lucide-react'

import {
  pilotDestinations,
  destinationCoordinates,
} from '../constants/destinations'

const transportCategories = [
  { value: 'all', label: 'All transportation' },
  { value: 'rental', label: 'All rentals' },
  { value: 'scooty', label: 'Scooty / Motorcycle rental' },
  { value: 'bicycle', label: 'Bicycle rental' },
  { value: 'car_rental', label: 'Car rental' },
  { value: 'public_transport', label: 'Public transportation' },
  { value: 'bus', label: 'Bus stops and stations' },
  { value: 'train', label: 'Railway stations' },
  { value: 'taxi', label: 'Taxi services' },
]

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900'

function TransportSearchForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    destination: 'Goa',
    ...destinationCoordinates.Goa,
    category: 'all',
    radius_km: 5,
    top_n: 5,
    ranking_method: 'distance',
    proximity_weight: 0.9,
    include_routes: false,
    route_limit: 3,
  })

  function handleChange(event) {
    const {
      name,
      value,
      type,
      checked,
    } = event.target

    setForm((previous) => {
      if (name === 'destination') {
        return {
          ...previous,
          destination: value,
          ...destinationCoordinates[value],
        }
      }

      return {
        ...previous,
        [name]:
          type === 'checkbox'
            ? checked
            : type === 'number' && value !== ''
              ? Number(value)
              : value,
      }
    })
  }

  function resetCoordinates() {
    setForm((previous) => ({
      ...previous,
      ...destinationCoordinates[previous.destination],
    }))
  }

  function handleSubmit(event) {
    event.preventDefault()

    onSubmit({
      ...form,
      route_limit: Math.min(
        form.route_limit,
        form.top_n
      ),
    })
  }

  const numberFields = [
    {
      name: 'latitude',
      label: 'Latitude',
      min: -90,
      max: 90,
      step: 'any',
    },
    {
      name: 'longitude',
      label: 'Longitude',
      min: -180,
      max: 180,
      step: 'any',
    },
    {
      name: 'radius_km',
      label: 'Search radius (km)',
      min: 0.1,
      max: 50,
      step: 0.1,
    },
    {
      name: 'top_n',
      label: 'Maximum results',
      min: 1,
      max: 20,
      step: 1,
    },
  ]

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"
    >
      <h2 className="text-lg font-semibold text-slate-900">
        Transportation search preferences
      </h2>

      <fieldset
        disabled={loading}
        className="mt-5 space-y-5 disabled:opacity-70"
      >
        <div className="grid gap-5 sm:grid-cols-2">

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
            Transportation category

            <select
              name="category"
              value={form.category}
              onChange={handleChange}
              className={inputClass}
            >
              {transportCategories.map((category) => (
                <option
                  key={category.value}
                  value={category.value}
                >
                  {category.label}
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
                step={field.step}
                required
                onChange={handleChange}
                className={inputClass}
              />
            </label>
          ))}

        </div>

        <button
          type="button"
          onClick={resetCoordinates}
          className="text-sm font-medium text-teal-700 hover:underline"
        >
          Reset coordinates
        </button>

        <label className="block text-sm font-medium text-slate-700">
          Ranking method

          <select
            name="ranking_method"
            value={form.ranking_method}
            onChange={handleChange}
            className={inputClass}
          >
            <option value="distance">
              Distance — nearest first
            </option>

            <option value="hybrid">
              Hybrid — distance and metadata
            </option>
          </select>
        </label>

        {form.ranking_method === 'hybrid' && (
          <label className="block text-sm font-medium text-slate-700">
            Proximity weight

            <input
              type="number"
              name="proximity_weight"
              value={form.proximity_weight}
              min={0}
              max={1}
              step={0.1}
              required
              onChange={handleChange}
              className={inputClass}
            />

            <span className="mt-2 block text-xs text-slate-500">
              Higher values prioritize nearby places.
              Metadata completeness is not a quality rating.
            </span>
          </label>
        )}

        <label className="flex items-center gap-3 text-sm text-slate-700">
          <input
            type="checkbox"
            name="include_routes"
            checked={form.include_routes}
            onChange={handleChange}
            className="h-4 w-4 accent-teal-700"
          />

          Include road route estimates
        </label>

        {form.include_routes && (
          <label className="block text-sm font-medium text-slate-700">
            Maximum places to route

            <input
              type="number"
              name="route_limit"
              value={form.route_limit}
              min={1}
              max={5}
              step={1}
              required
              onChange={handleChange}
              className={inputClass}
            />

            <span className="mt-2 block text-xs text-slate-500">
              Road routing uses an external service and
              may take longer or be unavailable.
            </span>
          </label>
        )}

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
            <Search size={20} />
          )}

          {loading
            ? 'Finding transportation...'
            : 'Find transportation'}
        </button>

      </fieldset>
    </form>
  )
}

export default TransportSearchForm
