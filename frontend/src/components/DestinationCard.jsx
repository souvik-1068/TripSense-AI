
import {
  MapPin,
  Wallet,
  Users,
  ChevronDown,
} from 'lucide-react'

import BudgetBreakdown from './BudgetBreakdown'

import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

function DestinationCard({
  recommendation,
  rank,
  totalBudget,
}) {
  const {
    destination,
    category,
    interests,
    recommendation_score,
    estimated_cost,
    cost_per_person,
    within_budget,
    remaining_budget,
    estimation_method,
    budget_breakdown,
    budget_note,
  } = recommendation

  const budgetUsage =
    totalBudget > 0
      ? (estimated_cost / totalBudget) * 100
      : 0

  const score = Number.isFinite(recommendation_score)
    ? recommendation_score.toFixed(3)
    : '—'

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
            <MapPin size={25} />
          </div>

          <div>
            <p className="text-xs font-medium text-teal-700">
              Recommendation #{rank}
            </p>

            <h3 className="mt-1 text-xl font-bold text-slate-900">
              {destination}
            </h3>

            <p className="text-sm text-slate-500">
              {formatLabel(category)}
            </p>
          </div>
        </div>

        <span
          className={`
            rounded-full px-3 py-1.5 text-xs font-medium
            ${within_budget
              ? 'bg-green-50 text-green-700'
              : 'bg-red-50 text-red-700'}
          `}
        >
          {within_budget
            ? 'Within budget'
            : 'Over budget'}
        </span>
      </div>

      <p className="mt-4 text-sm leading-relaxed text-slate-600">
        {interests}
      </p>

      <div className="mt-4 flex flex-wrap gap-2 text-xs">
        <span className="rounded-md bg-slate-100 px-2.5 py-1.5 text-slate-600">
          Ranking score: {score}
        </span>

        <span className="rounded-md bg-slate-100 px-2.5 py-1.5 text-slate-600">
          {formatLabel(estimation_method)} estimate
        </span>
      </div>

      <div className="mt-5 grid gap-4 border-t border-slate-200 pt-5 sm:grid-cols-2">
        <div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Wallet size={17} />
            Estimated total cost
          </div>

          <p className="mt-2 text-2xl font-bold text-slate-900">
            {formatCurrency(estimated_cost)}
          </p>
        </div>

        <div>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Users size={17} />
            Cost per person
          </div>

          <p className="mt-2 text-xl font-semibold text-slate-800">
            {formatCurrency(cost_per_person)}
          </p>
        </div>
      </div>

      <div className="mt-5">
        <div className="mb-2 flex flex-wrap justify-between gap-2 text-xs text-slate-600">
          <span>Budget utilization</span>
          <span>{budgetUsage.toFixed(1)}%</span>
        </div>

        <div
          role="progressbar"
          aria-label="Budget utilization"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.min(budgetUsage, 100)}
          aria-valuetext={`${budgetUsage.toFixed(1)}%`}
          className="h-2.5 overflow-hidden rounded-full bg-slate-100"
        >
          <div
            style={{
              width: `${Math.min(budgetUsage, 100)}%`,
            }}
            className={`h-full rounded-full ${
              within_budget
                ? 'bg-teal-600'
                : 'bg-red-500'
            }`}
          />
        </div>

        <p
          className={`mt-2 text-sm font-medium ${
            within_budget
              ? 'text-green-700'
              : 'text-red-700'
          }`}
        >
          {within_budget
            ? `Remaining budget: ${formatCurrency(remaining_budget)}`
            : `Budget exceeded by ${formatCurrency(Math.abs(remaining_budget))}`}
        </p>
      </div>

      {budget_breakdown && (
        <details className="group mt-5 rounded-xl border border-slate-200 p-4">
          <summary className="flex cursor-pointer list-none items-center justify-between text-sm font-semibold text-slate-700">
            View cost breakdown

            <ChevronDown
              size={18}
              className="transition-transform group-open:rotate-180"
            />
          </summary>

          <div className="mt-4">
            <BudgetBreakdown budget={budget_breakdown} />
          </div>
        </details>
      )}

      {budget_note && (
        <p className="mt-4 rounded-lg bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
          {budget_note}
        </p>
      )}

      <p className="mt-4 text-xs text-slate-500">
        Illustrative travel prices. Actual expenses may vary.
      </p>
    </article>
  )
}

export default DestinationCard
