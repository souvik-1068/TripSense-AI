
import { useState } from 'react'
import { Search, LoaderCircle } from 'lucide-react'

import {
  pilotDestinations,
  destinationCoordinates,
} from '../constants/destinations'

const cuisineOptions = [
  'Indian',
  'Seafood',
  'Chinese',
  'Italian',
  'Vegetarian',
  'Pizza',
  'Continental',
  'Fast food',
]

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900'

function PlaceSearchForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    destination: 'Goa',
    ...destinationCoordinates.Goa,
    food_preferences: '',
    radius_km: 5,
    top_n: 5,
    include_nightlife: true,
    strict_cuisine: false,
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

  function toggleCuisine(cuisine) {
    setForm((previous) => {
      const selected = previous.food_preferences
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)

      const exists = selected.some(
        (item) =>
          item.toLowerCase() === cuisine.toLowerCase()
      )

      const updated = exists
        ? selected.filter(
            (item) =>
              item.toLowerCase() !==
              cuisine.toLowerCase()
          )
        : [...selected, cuisine]

      return {
        ...previous,
        food_preferences: updated.join(', '),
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
      food_preferences: form.food_preferences.trim(),
      strict_cuisine:
        form.food_preferences.trim() !== '' &&
        form.strict_cuisine,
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
      label: 'Results per category',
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
        Discovery preferences
      </h2>

      <fieldset
        disabled={loading}
        className="mt-5 space-y-5 disabled:opacity-70"
      >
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

        <div className="grid gap-5 sm:grid-cols-2">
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
                onChange={handleChange}
                required
                className={inputClass}
              />
            </label>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-500">
            Coordinates default to the destination's
            reference search location.
          </p>

          <button
            type="button"
            onClick={resetCoordinates}
            className="text-xs font-medium text-teal-700 hover:underline"
          >
            Reset coordinates
          </button>
        </div>

        <div>
          <label
            htmlFor="food_preferences"
            className="text-sm font-medium text-slate-700"
          >
            Food preferences (optional)
          </label>

          <input
            id="food_preferences"
            name="food_preferences"
            value={form.food_preferences}
            onChange={handleChange}
            placeholder="e.g. seafood, Indian, pizza"
            maxLength={500}
            className={inputClass}
          />

          <div className="mt-3 flex flex-wrap gap-2">
            {cuisineOptions.map((cuisine) => {
              const selected = form.food_preferences
                .split(',')
                .some(
                  (item) =>
                    item.trim().toLowerCase() ===
                    cuisine.toLowerCase()
                )

              return (
                <button
                  key={cuisine}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => toggleCuisine(cuisine)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                    selected
                      ? 'border-teal-300 bg-teal-50 text-teal-800'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {cuisine}
                </button>
              )
            })}
          </div>
        </div>

        <label className="flex items-center gap-3 text-sm text-slate-700">
          <input
            type="checkbox"
            name="include_nightlife"
            checked={form.include_nightlife}
            onChange={handleChange}
            className="h-4 w-4 accent-teal-700"
          />

          Include nightlife
        </label>

        <div>
          <label className="flex items-center gap-3 text-sm text-slate-700">
            <input
              type="checkbox"
              name="strict_cuisine"
              checked={form.strict_cuisine}
              disabled={!form.food_preferences.trim()}
              onChange={handleChange}
              className="h-4 w-4 accent-teal-700"
            />

            Strict cuisine matching
          </label>

          <p className="mt-2 text-xs text-slate-500">
            Strict matching uses recorded cuisine tags.
            Restaurants with missing cuisine information
            may be excluded.
          </p>
        </div>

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
            ? 'Discovering places...'
            : 'Discover nearby places'}
        </button>
      </fieldset>
    </form>
  )
}

export default PlaceSearchForm
