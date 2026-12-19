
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

import PageHeader from '../components/PageHeader'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'
import BudgetBreakdown from '../components/BudgetBreakdown'

describe('PageHeader', () => {
  it('renders the page title and description', () => {
    render(
      <PageHeader
        title="Budget Estimator"
        description="Estimate your travel expenses."
      />
    )

    expect(
      screen.getByRole('heading', {
        name: 'Budget Estimator',
      })
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Estimate your travel expenses.'
      )
    ).toBeInTheDocument()
  })
})

describe('LoadingSpinner', () => {
  it('displays the loading message', () => {
    render(
      <LoadingSpinner message="Planning your trip..." />
    )

    expect(
      screen.getByRole('status')
    ).toHaveTextContent('Planning your trip...')
  })
})

describe('ErrorMessage', () => {
  it('displays an API error', () => {
    render(
      <ErrorMessage message="Backend unavailable" />
    )

    expect(
      screen.getByRole('alert')
    ).toHaveTextContent('Backend unavailable')
  })

  it('calls the retry handler', async () => {
    const user = userEvent.setup()
    const retry = vi.fn()

    render(
      <ErrorMessage
        message="Network failure"
        onRetry={retry}
      />
    )

    await user.click(
      screen.getByRole('button', {
        name: /try again/i,
      })
    )

    expect(retry).toHaveBeenCalledTimes(1)
  })

  it('hides retry when no handler is provided', () => {
    render(
      <ErrorMessage message="Unexpected error" />
    )

    expect(
      screen.queryByRole('button', {
        name: /try again/i,
      })
    ).not.toBeInTheDocument()
  })
})

describe('EmptyState', () => {
  it('displays an informative empty state', () => {
    render(
      <EmptyState
        title="No destinations found"
        description="Increase your travel budget."
      />
    )

    expect(
      screen.getByText('No destinations found')
    ).toBeInTheDocument()

    expect(
      screen.getByText('Increase your travel budget.')
    ).toBeInTheDocument()
  })
})

describe('BudgetBreakdown', () => {
  it('renders the estimated total and expenses', () => {
    render(
      <BudgetBreakdown
        budget={{
          breakdown: {
            accommodation: 3600,
            food: 4000,
            local_transport: 2200,
            activities: 2400,
            nightlife: 1400,
            intercity_transport: 0,
          },
          subtotal: 13600,
          buffer_percent: 10,
          buffer_cost: 1360,
          total_cost: 14960,
        }}
      />
    )

    expect(
      screen.getByText('₹14,960.00')
    ).toBeInTheDocument()

    expect(
      screen.getByText('₹3,600.00')
    ).toBeInTheDocument()
  })

  it('renders nothing without budget data', () => {
    const { container } = render(
      <BudgetBreakdown budget={null} />
    )

    expect(container).toBeEmptyDOMElement()
  })
})
