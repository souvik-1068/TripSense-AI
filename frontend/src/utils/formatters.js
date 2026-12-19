
const currencyFormatter = new Intl.NumberFormat(
  'en-IN',
  {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }
)

const numberFormatter = new Intl.NumberFormat('en-IN')

export function formatCurrency(value) {
  if (!Number.isFinite(value)) {
    return '—'
  }

  return currencyFormatter.format(value)
}

export function formatNumber(value) {
  if (!Number.isFinite(value)) {
    return '—'
  }

  return numberFormatter.format(value)
}

export function formatDistance(value) {
  if (!Number.isFinite(value) || value < 0) {
    return '—'
  }

  if (value < 1) {
    return `${Math.round(value * 1000)} m`
  }

  return `${value.toFixed(1)} km`
}

export function formatDuration(minutes) {
  if (!Number.isFinite(minutes) || minutes < 0) {
    return '—'
  }

  const roundedMinutes = Math.round(minutes)

  const hours = Math.floor(roundedMinutes / 60)
  const remainingMinutes = roundedMinutes % 60

  if (hours === 0) {
    return `${remainingMinutes} min`
  }

  if (remainingMinutes === 0) {
    return `${hours} hr`
  }

  return `${hours} hr ${remainingMinutes} min`
}

export function formatLabel(value) {
  if (typeof value !== 'string' || !value.trim()) {
    return '—'
  }

  return value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (character) =>
      character.toUpperCase()
    )
}
