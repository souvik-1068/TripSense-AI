
import { useState } from 'react'
import { CalendarDays, LoaderCircle } from 'lucide-react'

import {
  pilotDestinations,
  destinationCoordinates,
} from '../constants/destinations'

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm'

function ItineraryForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    destination: 'Jaipur',
    ...destinationCoordinates.Jaipur,
    interests: '',
    days: 3,
    daily_hours: 8,
    transport_mode: 'taxi',
    max_attractions_per_day: 4,
    start_time: '09:00',
    preferred_break_time: '12:30',
    break_minutes: 60,
    radius_km: 10,
    text_weight: 0.8,
    ranking_method: 'hybrid',
    require_text_match: true,
    candidate_limit: null,
  })

  const [formError, setFormError] = useState('')

  function handleChange(event) {
    const { name, value, type, checked } = event.target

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

    setFormError('')
  }

  function handleSubmit(event) {
    event.preventDefault()

    const [hours, minutes] =
      form.start_time.split(':').map(Number)

    const startMinute = hours * 60 + minutes
    const dailyMinutes = form.daily_hours * 60

    if (startMinute + dailyMinutes > 1440) {
      setFormError('The daily schedule cannot extend beyond midnight.')
      return
    }

    if (form.break_minutes > dailyMinutes) {
      setFormError('Break duration cannot exceed daily planning time.')
      return
    }

    if (
      form.ranking_method === 'content' &&
      !form.interests.trim()
    ) {
      setFormError('Enter interests for content-based ranking.')
      return
    }

    setFormError('')

    onSubmit({
      ...form,
      interests: form.interests.trim(),
    })
  }

  const numberFields = [
    { name: 'latitude', label: 'Latitude', min: -90, max: 90, step: 'any' },
    { name: 'longitude', label: 'Longitude', min: -180, max: 180, step: 'any' },
    { name: 'days', label: 'Trip duration (days)', min: 1, max: 14 },
    { name: 'daily_hours', label: 'Daily planning hours', min: 1, max: 16 },
    { name: 'max_attractions_per_day', label: 'Maximum attractions per day', min: 1, max: 8 },
    { name: 'break_minutes', label: 'Break duration (minutes)', min: 0, max: 960 },
    { name: 'radius_km', label: 'Search radius (km)', min: 0.1, max: 50, step: 0.1 },
  ]

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"
    >
      <h2 className="text-lg font-semibold">
        Itinerary preferences
      </h2>

      <fieldset disabled={loading} className="mt-5 space-y-5">
        <div className="grid gap-5 sm:grid-cols-2">

          <label className="block text-sm font-medium">
            Destination
            <select
              name="destination"
              value={form.destination}
              onChange={handleChange}
              className={inputClass}
            >
              {pilotDestinations.map((destination) => (
                <option key={destination} value={destination}>
                  {destination}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-sm font-medium">
            Transportation
            <select
              name="transport_mode"
              value={form.transport_mode}
              onChange={handleChange}
              className={inputClass}
            >
              <option value="walking">Walking</option>
              <option value="scooty">Scooty / Motorcycle</option>
              <option value="taxi">Taxi</option>
              <option value="public">Public transport</option>
            </select>
          </label>

          {numberFields.map((field) => (
            <label key={field.name} className="block text-sm font-medium">
              {field.label}
              <input
                type="number"
                name={field.name}
                value={form[field.name]}
                min={field.min}
                max={field.max}
                step={field.step || 1}
                required
                onChange={handleChange}
                className={inputClass}
              />
            </label>
          ))}

          <label className="block text-sm font-medium">
            Daily start time
            <input
              type="time"
              name="start_time"
              value={form.start_time}
              onChange={handleChange}
              required
              className={inputClass}
            />
          </label>

          <label className="block text-sm font-medium">
            Preferred break time
            <input
              type="time"
              name="preferred_break_time"
              value={form.preferred_break_time}
              onChange={handleChange}
              required
              className={inputClass}
            />
          </label>

          <label className="block text-sm font-medium">
            Ranking method
            <select
              name="ranking_method"
              value={form.ranking_method}
              onChange={handleChange}
              className={inputClass}
            >
              <option value="hybrid">Hybrid</option>
              <option value="content">Interest based</option>
              <option value="distance">Distance based</option>
            </select>
          </label>
        </div>

        <button
          type="button"
          onClick={() =>
            setForm((previous) => ({
              ...previous,
              ...destinationCoordinates[previous.destination],
            }))
          }
          className="text-sm font-medium text-teal-700 hover:underline"
        >
          Reset accommodation coordinates
        </button>

        <p className="text-xs text-slate-500">
          Enter your accommodation coordinates if known.
          Otherwise, the destination reference location is used.
        </p>

        <label className="block text-sm font-medium">
          Travel interests (optional)
          <textarea
            name="interests"
            value={form.interests}
            onChange={handleChange}
            placeholder="e.g. history, culture, nature, photography"
            maxLength={500}
            rows={3}
            className={inputClass}
          />
        </label>

        {form.ranking_method === 'hybrid' && (
          <label className="block text-sm font-medium">
            Interest similarity weight
            <input
              type="number"
              name="text_weight"
              value={form.text_weight}
              min={0}
              max={1}
              step={0.1}
              required
              onChange={handleChange}
              className={inputClass}
            />
          </label>
        )}

        <label className="flex items-center gap-3 text-sm">
          <input
            type="checkbox"
            name="require_text_match"
            checked={form.require_text_match}
            onChange={handleChange}
            className="h-4 w-4 accent-teal-700"
          />
          Require matching interests when applicable
        </label>

        {formError && (
          <p role="alert" className="text-sm text-red-700">
            {formError}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-teal-700 px-5 py-3 font-semibold text-white hover:bg-teal-800 disabled:opacity-60"
        >
          {loading ? (
            <LoaderCircle size={20} className="animate-spin" />
          ) : (
            <CalendarDays size={20} />
          )}

          {loading ? 'Generating itinerary...' : 'Generate itinerary'}
        </button>
      </fieldset>
    </form>
  )
}

export default ItineraryForm
