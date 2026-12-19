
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

import TripPlannerForm from '../components/TripPlannerForm'

describe('TripPlannerForm', () => {
  it('renders the interest selection', () => {
    render(
      <TripPlannerForm
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    expect(
      screen.getByRole('button', {
        name: 'Beaches',
        exact: true,
      })
    ).toBeInTheDocument()
  })

  it('selects an interest', async () => {
    const user = userEvent.setup()

    render(
      <TripPlannerForm
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    const interest = screen.getByRole('button', {
      name: 'Beaches',
      exact: true,
    })

    await user.click(interest)

    expect(interest)
      .toHaveAttribute('aria-pressed', 'true')
  })

  it('deselects an interest', async () => {
    const user = userEvent.setup()

    render(
      <TripPlannerForm
        onSubmit={vi.fn()}
        loading={false}
      />
    )

    const interest = screen.getByRole('button', {
      name: 'Beaches',
      exact: true,
    })

    await user.click(interest)
    await user.click(interest)

    expect(interest)
      .toHaveAttribute('aria-pressed', 'false')
  })

  it('submits the selected preferences', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()

    const { container } = render(
      <TripPlannerForm
        onSubmit={onSubmit}
        loading={false}
      />
    )

    await user.click(
      screen.getByRole('button', {
        name: 'Beaches',
        exact: true,
      })
    )

    await user.click(
      container.querySelector('button[type="submit"]')
    )

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        interests: 'Beaches',
        total_budget: 20000,
        days: 4,
        travelers: 2,
        affordable_only: true,
      })
    )
  })

  it('does not submit without interests', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()

    const { container } = render(
      <TripPlannerForm
        onSubmit={onSubmit}
        loading={false}
      />
    )

    await user.click(
      container.querySelector('button[type="submit"]')
    )

    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('disables submission while loading', () => {
    const { container } = render(
      <TripPlannerForm
        onSubmit={vi.fn()}
        loading={true}
      />
    )

    expect(
      container.querySelector('button[type="submit"]')
    ).toBeDisabled()
  })
})
