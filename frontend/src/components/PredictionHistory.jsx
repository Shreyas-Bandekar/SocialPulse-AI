function PredictionHistory({ predictions, loading, error, onRetry }) {
  return (
    <div className="history-card">
      <div className="history-toolbar">
        <div>
          <h3>Latest predictions</h3>
          <p>Showing the most recent 50 saved results</p>
        </div>
        <button
          className="quiet-button"
          type="button"
          onClick={onRetry}
          disabled={loading}
        >
          <span aria-hidden="true">↻</span>
          Refresh
        </button>
      </div>

      {error && (
        <div className="notice notice-error history-notice" role="alert">
          <span>{error}</span>
          <button type="button" onClick={onRetry}>
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="history-loading" role="status">
          <span className="button-spinner" aria-hidden="true" />
          Loading prediction history…
        </div>
      ) : error ? null : predictions.length === 0 ? (
        <div className="history-empty">
          <span className="empty-chart-icon" aria-hidden="true">
            ◷
          </span>
          <p className="empty-title">No saved predictions yet</p>
          <p>Your analyzed posts will show up here.</p>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="history-table">
            <thead>
              <tr>
                <th scope="col">Prediction</th>
                <th scope="col">Text</th>
                <th scope="col">Sentiment</th>
                <th scope="col">Created</th>
              </tr>
            </thead>
            <tbody>
              {predictions.map((prediction) => (
                <tr key={prediction.prediction_id}>
                  <td className="prediction-id">
                    #{prediction.prediction_id}
                  </td>
                  <td className="history-text" title={prediction.text}>
                    {prediction.text}
                  </td>
                  <td>
                    <span
                      className={`sentiment-badge ${prediction.sentiment}`}
                    >
                      <span className="sentiment-dot" />
                      {prediction.sentiment}
                    </span>
                  </td>
                  <td className="history-date">
                    {formatDate(prediction.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function formatDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }
  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

export default PredictionHistory
