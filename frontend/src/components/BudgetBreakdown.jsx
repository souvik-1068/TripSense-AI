
import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

function BudgetBreakdown({ budget }) {
  if (!budget?.breakdown) {
    return null
  }

  const entries = Object.entries(budget.breakdown)

  return (
    <div className="space-y-3">
      {entries.map(([category, amount]) => (
        <div
          key={category}
          className="flex items-center justify-between gap-4 text-sm"
        >
          <span className="text-slate-600">
            {formatLabel(category)}
          </span>

          <span className="font-medium text-slate-800">
            {formatCurrency(amount)}
          </span>
        </div>
      ))}

      <div className="space-y-3 border-t border-slate-200 pt-3">
        <div className="flex justify-between gap-4 text-sm">
          <span className="text-slate-600">
            Subtotal
          </span>

          <span>
            {formatCurrency(budget.subtotal)}
          </span>
        </div>

        <div className="flex justify-between gap-4 text-sm">
          <span className="text-slate-600">
            Buffer ({budget.buffer_percent}%)
          </span>

          <span>
            {formatCurrency(budget.buffer_cost)}
          </span>
        </div>

        <div className="flex justify-between gap-4 font-semibold text-slate-900">
          <span>Total estimated cost</span>

          <span>
            {formatCurrency(budget.total_cost)}
          </span>
        </div>
      </div>

      <p className="text-xs leading-relaxed text-slate-500">
        Prices are illustrative estimates, not verified
        booking prices.
      </p>
    </div>
  )
}

export default BudgetBreakdown
