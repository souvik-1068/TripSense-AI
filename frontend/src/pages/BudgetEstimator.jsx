
import {
  Wallet,
  Users,
  Hotel,
  CalendarDays,
} from 'lucide-react'

import { useSearchParams } from 'react-router-dom'

import { travelApi } from '../api/travelApi'
import { useApiMutation } from '../hooks/useApiMutation'

import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

import PageHeader from '../components/PageHeader'
import BudgetForm from '../components/BudgetForm'
import BudgetChart from '../components/BudgetChart'
import BudgetBreakdown from '../components/BudgetBreakdown'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

function BudgetEstimator() {
  const [searchParams] = useSearchParams()

  const initialDestination =
    searchParams.get('destination') || 'Goa'

  const {
    data,
    loading,
    error,
    execute,
    retry,
  } = useApiMutation(travelApi.estimateBudget)

  const stats = data
    ? [
        {
          label: 'Total estimated cost',
          value: formatCurrency(data.total_cost),
          icon: Wallet,
        },
        {
          label: 'Cost per person',
          value: formatCurrency(data.cost_per_person),
          icon: Users,
        },
        {
          label: 'Accommodation',
          value: `${data.rooms} rooms`,
          icon: Hotel,
        },
        {
          label: 'Trip duration',
          value: `${data.days} days / ${data.nights} nights`,
          icon: CalendarDays,
        },
      ]
    : []

  return (
    <div>
      <PageHeader
        title="Budget Estimator"
        description="Estimate accommodation, food, transportation, activities and other travel expenses."
      />

      <BudgetForm
        key={initialDestination}
        initialDestination={initialDestination}
        onSubmit={execute}
        loading={loading}
      />

      <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
        Detailed estimates are currently available for
        Puri, Goa, Jaipur, Manali and Darjeeling.
        Prices are illustrative and may differ from
        actual travel expenses.
      </p>

      <section
        aria-label="Budget estimation results"
        aria-busy={loading}
        className="mt-8"
      >
        {loading ? (
          <LoadingSpinner message="Calculating your trip expenses..." />

        ) : error ? (
          <ErrorMessage
            title="Unable to estimate budget"
            message={error}
            onRetry={retry}
          />

        ) : data ? (
          <>
            <h2 className="text-xl font-bold text-slate-900">
              Estimated budget for {data.destination}
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              {data.travelers} travelers
              {' · '}
              {formatLabel(data.travel_style)} style
              {' · '}
              {formatLabel(data.transport_mode)}
            </p>

            <div className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {stats.map((stat) => {
                const Icon = stat.icon

                return (
                  <div
                    key={stat.label}
                    className="rounded-xl border border-slate-200 bg-white p-5"
                  >
                    <Icon
                      size={24}
                      className="text-teal-700"
                    />

                    <p className="mt-4 text-xl font-bold text-slate-900">
                      {stat.value}
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      {stat.label}
                    </p>
                  </div>
                )
              })}
            </div>

            {data.total_budget != null && (
              <div
                className={`mt-5 rounded-xl border p-5 ${
                  data.within_budget
                    ? 'border-green-200 bg-green-50 text-green-800'
                    : 'border-red-200 bg-red-50 text-red-800'
                }`}
              >
                <h3 className="font-semibold">
                  {data.within_budget
                    ? 'Your trip is within budget'
                    : 'Your trip exceeds the budget'}
                </h3>

                <p className="mt-2 text-sm">
                  Your total budget:{' '}
                  {formatCurrency(data.total_budget)}
                </p>

                <p className="mt-1 text-sm font-medium">
                  {data.within_budget
                    ? 'Remaining budget: '
                    : 'Budget exceeded by: '}

                  {formatCurrency(
                    Math.abs(data.remaining_budget)
                  )}
                </p>
              </div>
            )}

            <div className="mt-6 grid gap-5 lg:grid-cols-2">

              <article className="min-w-0 rounded-xl border border-slate-200 bg-white p-5">
                <h3 className="mb-4 font-semibold text-slate-900">
                  Expense distribution
                </h3>

                <BudgetChart budget={data} />
              </article>

              <article className="rounded-xl border border-slate-200 bg-white p-5">
                <h3 className="mb-5 font-semibold text-slate-900">
                  Detailed cost breakdown
                </h3>

                <BudgetBreakdown budget={data} />
              </article>

            </div>
          </>

        ) : (
          <EmptyState
            icon={Wallet}
            title="Understand your travel expenses"
            description="Select a destination and enter your trip preferences to receive a detailed cost estimate."
          />
        )}
      </section>
    </div>
  )
}

export default BudgetEstimator
