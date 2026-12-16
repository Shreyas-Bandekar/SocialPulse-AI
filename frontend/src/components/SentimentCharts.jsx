import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const chartColors = {
  positive: '#16a477',
  neutral: '#e7a63d',
  negative: '#e26670',
}

function SentimentCharts({ stats, loading, error, onRetry }) {
  if (loading && !stats) {
    return (
      <div className="charts-grid">
        <div className="chart-card chart-loading" />
        <div className="chart-card chart-loading" />
      </div>
    )
  }

  if (error && !stats) {
    return (
      <div className="chart-card chart-message">
        <p className="error-title">Analytics could not be loaded</p>
        <p>{error}</p>
        <button className="quiet-button" type="button" onClick={onRetry}>
          Retry
        </button>
      </div>
    )
  }

  if (!stats || stats.total_predictions === 0) {
    return (
      <div className="chart-card chart-message">
        <span className="empty-chart-icon" aria-hidden="true">
          ◌
        </span>
        <p className="empty-title">No predictions to chart yet</p>
        <p>Analyze a post and your sentiment analytics will appear here.</p>
      </div>
    )
  }

  const chartData = [
    { name: 'Positive', key: 'positive', count: stats.positive },
    { name: 'Neutral', key: 'neutral', count: stats.neutral },
    { name: 'Negative', key: 'negative', count: stats.negative },
  ]

  return (
    <div className="charts-grid">
      <article className="chart-card">
        <div className="chart-heading">
          <div>
            <h3>Sentiment mix</h3>
            <p>Share of all predictions</p>
          </div>
          <span className="chart-total">
            {Number(stats.total_predictions).toLocaleString()} total
          </span>
        </div>
        <div className="chart-area">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData}
                dataKey="count"
                nameKey="name"
                innerRadius={66}
                outerRadius={94}
                paddingAngle={4}
                stroke="none"
              >
                {chartData.map((item) => (
                  <Cell key={item.key} fill={chartColors[item.key]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => [value, 'Predictions']} />
              <Legend
                verticalAlign="bottom"
                height={36}
                iconType="circle"
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </article>

      <article className="chart-card">
        <div className="chart-heading">
          <div>
            <h3>Prediction volume</h3>
            <p>Count by sentiment label</p>
          </div>
          <span className="chart-period">All time</span>
        </div>
        <div className="chart-area">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              margin={{ top: 12, right: 8, left: -20, bottom: 0 }}
            >
              <CartesianGrid
                stroke="#edf0f4"
                strokeDasharray="4 4"
                vertical={false}
              />
              <XAxis
                dataKey="name"
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#858b98', fontSize: 12 }}
              />
              <YAxis
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#858b98', fontSize: 12 }}
              />
              <Tooltip formatter={(value) => [value, 'Predictions']} />
              <Bar dataKey="count" name="Predictions" radius={[7, 7, 0, 0]}>
                {chartData.map((item) => (
                  <Cell key={item.key} fill={chartColors[item.key]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </article>
    </div>
  )
}

export default SentimentCharts
