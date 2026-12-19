
import {
  describe,
  it,
  expect,
  vi,
} from 'vitest'

import {
  render,
  screen,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import TripPlanner from '../pages/TripPlanner'
import { travelApi } from '../api/travelApi'

const mockResult = {
  interests: 'Beaches',
  days: 4,
  travelers: 2,
  total_budget: 20000,
  travel_style: 'budget',
  transport_mode: 'public',
  affordable_only: true,
  currency: 'INR',

  recommendations: [
    {
      destination: 'Goa',
      category: 'beach',
      interests: 'beaches, nightlife',
      recommendation_score: 0.85,
      estimated_cost: 14740,
      cost_per_person: 7370,
      within_budget: true,
      remaining_budget: 5260,
      estimation_method: 'detailed',
      budget_breakdown: null,
      price_status: 'illustrative',
      budget_note: 'Illustrative travel costs.',
    },
  ],
}

async function submitTrip(user, container) {
  await user.click(
    screen.getByRole('button', {
      name: 'Beaches',
      exact: true,
    })
  )

  await user.click(
    container.querySelector('button[type="submit"]')
  )
}

describe('Trip planner integration', () => {
  it('displays a destination recommendation', async () => {
    const user = userEvent.setup()

    const request = vi.spyOn(
      travelApi,
      'planTrip'
    ).mockResolvedValue(mockResult)

    const { container } = render(<TripPlanner />)

    await submitTrip(user, container)

    expect(
      await screen.findByText('Goa', {
        exact: true,
      })
    ).toBeInTheDocument()

    expect(
      screen.getByText('₹14,740.00')
    ).toBeInTheDocument()

    expect(request).toHaveBeenCalledTimes(1)
  })

  it('handles an empty recommendation response', async () => {
    const user = userEvent.setup()

    const request = vi.spyOn(
      travelApi,
      'planTrip'
    ).mockResolvedValue({
      ...mockResult,
      recommendations: [],
    })

    const { container } = render(<TripPlanner />)

    await submitTrip(user, container)

    expect(request).toHaveBeenCalledTimes(1)

    expect(
      await screen.findByText(/no.*(?:destinations|recommendations)/i)
    ).toBeInTheDocument()
  })

  it('recovers from an API failure', async () => {
    const user = userEvent.setup()

    const request = vi.spyOn(
      travelApi,
      'planTrip'
    )
      .mockRejectedValueOnce(
        new Error('Backend unavailable')
      )
      .mockResolvedValueOnce(mockResult)

    const { container } = render(<TripPlanner />)

    await submitTrip(user, container)

    expect(
      await screen.findByRole('alert')
    ).toHaveTextContent('Backend unavailable')

    await user.click(
      screen.getByRole('button', {
        name: /try again/i,
      })
    )

    expect(
      await screen.findByText('Goa', {
        exact: true,
      })
    ).toBeInTheDocument()

    expect(request).toHaveBeenCalledTimes(2)
  })
})
