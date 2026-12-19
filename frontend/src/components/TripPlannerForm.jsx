
import { useState } from 'react'
import { Compass, LoaderCircle } from 'lucide-react'

import {
  travelInterests,
  travelStyles,
  transportModes,
  defaultTripPreferences,
} from '../constants/travelOptions'

const inputClass =
  'mt-2 w-full rounded-lg border border-slate-300 ' +
  'bg-white px-3 py-2.5 text-sm text-slate-900 ' +
  'focus:border-teal-600 focus:outline-teal-600'

function NumberField({
  label,
  name,
  value,
  min,
  max,
  step = 1,
  onChange,
  description,
}) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-700">
        {label}
      </span>

      <input
        type="number"
        name={name}
        value={value}
        min={min}
        max={max}
        step={step}
        required
        onChange={onChange}
        className={inputClass}
      />

      {description && (
        <span className="mt-1 block text-xs text-slate-500">
          {description}
        </span>
      )}
    </label>
  )
}

function SelectField({
  label,
  name,
  value,
  options,
  onChange,
}) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-700">
        {label}
      </span>

      <select
        name={name}
        value={value}
        onChange={onChange}
        className={inputClass}
      >
        {options.map((option) => (
          <option
            key={option.value}
            value={option.value}
          >
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

function TripPlannerForm({ onSubmit, loading }) {
  const [form, setForm] = useState({
    ...defaultTripPreferences,
  })

  const [formError, setFormError] = useState('')

  function handleChange(event) {
    const { name, value, type, checked } =
      event.target

    setForm((previous) => {
      const next = {
        ...previous,
        [name]:
          type === 'checkbox'
            ? checked
            : type === 'number'
              ? value === ''
                ? ''
                : Number(value)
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

    setFormError('')
  }

  function toggleInterest(interest) {
    setForm((previous) => {
      const selected = previous.interests
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)

      const exists = selected.some(
        (item) =>
          item.toLowerCase() === interest.toLowerCase()
      )

      const updated = exists
        ? selected.filter(
            (item) =>
              item.toLowerCase() !==
              interest.toLowerCase()
          )
        : [...selected, interest]

      return {
        ...previous,
        interests: updated.join(', '),
      }
    })

    setFormError('')
  }

  function handleSubmit(event) {
    event.preventDefault()

    const interests = form.interests.trim()

    if (!interests) {
      setFormError(
        'Please enter at least one travel interest.'
      )
      return
    }

    if (interests.length > 500) {
      setFormError(
        'Travel interests must not exceed 500 characters.'
      )
      return
    }

    if (form.nightlife_outings > form.days) {
      setFormError(
        'Nightlife outings cannot exceed trip duration.'
      )
      return
    }

    setFormError('')

    onSubmit({
      ...form,
      interests,
    })
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-7"
    >
      <h2 className="text-lg font-semibold text-slate-900">
        Your travel preferences
      </h2>

      <fieldset
        disabled={loading}
        className="mt-6 space-y-6 disabled:opacity-70"
      >
        <div>
          <label
            htmlFor="interests"
            className="text-sm font-medium text-slate-700"
          >
            Travel interests
          </label>

          <textarea
            id="interests"
            name="interests"
            value={form.interests}
            onChange={handleChange}
            placeholder="e.g. beaches, adventure, nightlife"
            rows={3}
            maxLength={500}
            required
            className={inputClass}
          />

          <div className="mt-3 flex flex-wrap gap-2">
            {travelInterests.map((interest) => {
              const selected = form.interests
                .split(',')
                .some(
                  (item) =>
                    item.trim().toLowerCase() ===
                    interest.toLowerCase()
                )

              return (
                <button
                  key={interest}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => toggleInterest(interest)}
                  className={`
                    rounded-full border px-3 py-1.5
                    text-xs font-medium transition-colors
                    ${selected
                      ? 'border-teal-300 bg-teal-50 text-teal-800'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'}
                  `}
                >
                  {interest}
                </button>
              )
            })}
          </div>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <NumberField
            label="Total trip budget (₹)"
            name="total_budget"
            value={form.total_budget}
            min={1}
            step={0.01}
            onChange={handleChange}
            description="Combined budget for all travelers"
          />

          <NumberField
            label="Trip duration (days)"
            name="days"
            value={form.days}
            min={1}
            max={14}
            onChange={handleChange}
          />

          <NumberField
            label="Number of travelers"
            name="travelers"
            value={form.travelers}
            min={1}
            max={20}
            onChange={handleChange}
          />

          <SelectField
            label="Travel style"
            name="travel_style"
            value={form.travel_style}
            options={travelStyles}
            onChange={handleChange}
          />

          <SelectField
            label="Local transportation"
            name="transport_mode"
            value={form.transport_mode}
            options={transportModes}
            onChange={handleChange}
          />

          <NumberField
            label="Nightlife outings"
            name="nightlife_outings"
            value={form.nightlife_outings}
            min={0}
            max={form.days || 14}
            onChange={handleChange}
          />

          <NumberField
            label="Intercity travel cost (₹)"
            name="intercity_cost"
            value={form.intercity_cost}
            min={0}
            step={0.01}
            onChange={handleChange}
            description="Total for all travelers"
          />

          <NumberField
            label="Emergency buffer (%)"
            name="buffer_percent"
            value={form.buffer_percent}
            min={0}
            max={100}
            step={0.1}
            onChange={handleChange}
          />

          <NumberField
            label="Maximum recommendations"
            name="top_n"
            value={form.top_n}
            min={1}
            max={20}
            onChange={handleChange}
          />
        </div>

        <label className="flex items-center gap-3">
          <input
            type="checkbox"
            name="affordable_only"
            checked={form.affordable_only}
            onChange={handleChange}
            className="h-4 w-4 accent-teal-700"
          />

          <span className="text-sm text-slate-700">
            Show only affordable destinations
          </span>
        </label>

        {formError && (
          <p
            role="alert"
            className="text-sm text-red-600"
          >
            {formError}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-teal-700 px-5 py-3 font-semibold text-white hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <LoaderCircle
              size={20}
              className="animate-spin"
            />
          ) : (
            <Compass size={20} />
          )}

          {loading
            ? 'Finding destinations...'
            : 'Find my destinations'}
        </button>
      </fieldset>
    </form>
  )
}

export default TripPlannerForm
