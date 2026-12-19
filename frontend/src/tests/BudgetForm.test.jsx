
import {
  describe,
  it,
  expect,
  vi,
} from 'vitest'

import {
  render
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'

import BudgetForm from '../components/BudgetForm'

describe('BudgetForm', () => {
  it('uses the requested initial destination', () => {
    const { container } = render(
      <BudgetForm
        initialDestination="Jaipur"
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    expect(
      container.querySelector('[name="destination"]')
    ).toHaveValue('Jaipur')
  })

  it('falls back to Goa for unsupported destinations', () => {
    const { container } = render(
      <BudgetForm
        initialDestination="Mumbai"
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    expect(
      container.querySelector('[name="destination"]')
    ).toHaveValue('Goa')
  })

  it('allows selecting a different destination', async () => {
    const user = userEvent.setup()

    const { container } = render(
      <BudgetForm
        initialDestination="Goa"
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    const select = container.querySelector(
      '[name="destination"]'
    )

    await user.selectOptions(select, 'Puri')

    expect(select).toHaveValue('Puri')
  })

  it('submits the default budget preferences', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()

    const { container } = render(
      <BudgetForm
        initialDestination="Goa"
        onSubmit={onSubmit}
        loading={false}
      />
    )

    await user.click(
      container.querySelector('button[type="submit"]')
    )

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        destination: 'Goa',
        days: 4,
        travelers: 2,
        travel_style: 'budget',
        transport_mode: 'public',
        total_budget: null,
      })
    )
  })

  it('disables submission while loading', () => {
    const { container } = render(
      <BudgetForm
        initialDestination="Goa"
        onSubmit={vi.fn()}
        loading={true}
      />
    )

    expect(
      container.querySelector('button[type="submit"]')
    ).toBeDisabled()
  })

  it('rejects a trip duration of zero', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()

    const { container } = render(
      <BudgetForm
        initialDestination="Goa"
        onSubmit={onSubmit}
        loading={false}
      />
    )

    const days = container.querySelector('[name="days"]')

    await user.clear(days)
    await user.type(days, '0')

    expect(days).toBeInvalid()

    await user.click(
      container.querySelector('button[type="submit"]')
    )

    expect(onSubmit).not.toHaveBeenCalled()
  })
})
