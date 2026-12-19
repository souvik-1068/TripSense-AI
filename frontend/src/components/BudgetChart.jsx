
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'

import {
  formatCurrency,
  formatLabel,
} from '../utils/formatters'

const categoryColors = {
  accommodation: '#0f766e',
  food: '#14b8a6',
  local_transport: '#3b82f6',
  activities: '#f59e0b',
  nightlife: '#8b5cf6',
  intercity_transport: '#ec4899',
  buffer: '#94a3b8',
}

function BudgetChart({ budget }) {
  if (!budget?.breakdown) {
    return null
  }

  const chartData = [
    ...Object.entries(budget.breakdown).map(
      ([category, amount]) => ({
        name: formatLabel(category),
        value: amount,
        color:
          categoryColors[category] || '#64748b',
      })
    ),
    {
      name: 'Emergency Buffer',
      value: budget.buffer_cost,
      color: categoryColors.buffer,
    },
  ].filter(
    (item) =>
      Number.isFinite(item.value) &&
      item.value > 0
  )

  if (chartData.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-slate-500">
        No expenses to visualize.
      </p>
    )
  }

  return (
    <div>
      <div className="h-64 w-full min-w-0">
        <ResponsiveContainer
          width="100%"
          height="100%"
        >
          <PieChart>
            <Pie
              data={chartData}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius="52%"
              outerRadius="80%"
              paddingAngle={2}
              stroke="none"
              isAnimationActive={false}
            >
              {chartData.map((item) => (
                <Cell
                  key={item.name}
                  fill={item.color}
                />
              ))}
            </Pie>

            <Tooltip
              formatter={(value) =>
                formatCurrency(Number(value))
              }
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="space-y-3">
        {chartData.map((item) => (
          <div
            key={item.name}
            className="flex items-center justify-between gap-3 text-sm"
          >
            <div className="flex items-center gap-2">
              <span
                className="h-3 w-3 shrink-0 rounded-sm"
                style={{
                  backgroundColor: item.color,
                }}
              />

              <span className="text-slate-600">
                {item.name}
              </span>
            </div>

            <span className="font-medium text-slate-800">
              {formatCurrency(item.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default BudgetChart
