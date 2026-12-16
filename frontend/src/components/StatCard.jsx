function StatCard({ title, value, note, tone, symbol, loading }) {
  return (
    <article className={`stat-card ${tone} rounded-2xl bg-white p-5 shadow-sm`}>
      <div className="stat-card-top">
        <span className="stat-title">{title}</span>
        <span className="stat-symbol" aria-hidden="true">
          {symbol}
        </span>
      </div>
      <div className="stat-value" aria-live="polite">
        {loading ? (
          <span className="value-skeleton" />
        ) : value === undefined ? (
          '—'
        ) : (
          Number(value).toLocaleString()
        )}
      </div>
      <p className="stat-note">{note}</p>
    </article>
  )
}

export default StatCard
