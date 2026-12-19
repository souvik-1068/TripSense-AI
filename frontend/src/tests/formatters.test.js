
import { describe, it, expect } from 'vitest'

import {
  formatCurrency,
  formatNumber,
  formatDistance,
  formatDuration,
  formatLabel,
} from '../utils/formatters'


describe('formatCurrency', () => {
  it('formats Indian currency', () => {
    expect(formatCurrency(14960)).toBe('₹14,960.00')
  })

  it('formats zero', () => {
    expect(formatCurrency(0)).toBe('₹0.00')
  })

  it('uses Indian digit grouping', () => {
    expect(formatCurrency(100000)).toBe('₹1,00,000.00')
  })

  it.each([null, undefined, NaN, Infinity])(
    'handles invalid value %s',
    (value) => {
      expect(formatCurrency(value)).toBe('—')
    }
  )
})


describe('formatNumber', () => {
  it('formats large numbers', () => {
    expect(formatNumber(100000)).toBe('1,00,000')
  })

  it('handles invalid numbers', () => {
    expect(formatNumber(NaN)).toBe('—')
  })
})

describe('formatDistance', () => {
  it('formats short distances in meters', () => {
    expect(formatDistance(0.5)).toBe('500 m')
  })

  it('formats longer distances in kilometers', () => {
    expect(formatDistance(2.34)).toBe('2.3 km')
  })

  it('rejects negative distances', () => {
    expect(formatDistance(-1)).toBe('—')
  })
})

describe('formatDuration', () => {
  it('formats durations below one hour', () => {
    expect(formatDuration(30)).toBe('30 min')
  })

  it('formats hours and minutes', () => {
    expect(formatDuration(90)).toBe('1 hr 30 min')
  })
})

describe('formatLabel', () => {
  it('formats underscore-separated labels', () => {
    expect(formatLabel('public_transport'))
      .toBe('Public Transport')
  })

  it('formats single words', () => {
    expect(formatLabel('walking')).toBe('Walking')
  })

  it('handles missing values', () => {
    expect(formatLabel(null)).toBe('—')
  })
})
