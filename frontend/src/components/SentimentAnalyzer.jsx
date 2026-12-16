import { useState } from 'react'
import { apiClient, getApiErrorMessage } from '../api/client'

function SentimentAnalyzer({ onPredictionSaved }) {
  const [text, setText] = useState('')
  const [prediction, setPrediction] = useState(null)
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setPrediction(null)

    if (!text.trim()) {
      setError('Enter some text before analyzing it.')
      return
    }

    setIsSubmitting(true)
    try {
      const response = await apiClient.post('/api/sentiment/predict', { text })
      setPrediction(response.data)
      setText('')
      await onPredictionSaved()
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="analyzer-card">
      <form className="analyzer-form" onSubmit={handleSubmit}>
        <label className="field-label" htmlFor="post-text">
          Your post or message
        </label>
        <textarea
          id="post-text"
          className="text-input"
          rows="4"
          placeholder="Paste a social post here to analyze its sentiment..."
          value={text}
          onChange={(event) => setText(event.target.value)}
          disabled={isSubmitting}
        />
        <div className="analyzer-form-footer">
          <span className="helper-text">
            Your text is analyzed and the prediction is saved to history.
          </span>
          <button
            className="primary-button"
            type="submit"
            disabled={isSubmitting || !text.trim()}
          >
            {isSubmitting ? (
              <>
                <span className="button-spinner" aria-hidden="true" />
                Analyzing…
              </>
            ) : (
              <>
                Analyze sentiment
                <span aria-hidden="true">→</span>
              </>
            )}
          </button>
        </div>
      </form>

      {error && (
        <div className="notice notice-error analyzer-notice" role="alert">
          {error}
        </div>
      )}

      {prediction && (
        <div className="prediction-result" role="status">
          <div className="result-leading">
            <span
              className={`sentiment-badge ${prediction.sentiment}`}
            >
              <span className="sentiment-dot" />
              {prediction.sentiment}
            </span>
            <span className="result-caption">Predicted sentiment</span>
          </div>
          <div className="result-details">
            <div>
              <span className="detail-label">Prediction ID</span>
              <strong>#{prediction.prediction_id}</strong>
            </div>
            <div>
              <span className="detail-label">Sentiment ID</span>
              <strong>{prediction.sentiment_id}</strong>
            </div>
            {typeof prediction.confidence_score === 'number' && (
              <div>
                <span className="detail-label">Confidence</span>
                <strong>
                  {(prediction.confidence_score * 100).toFixed(1)}%
                </strong>
              </div>
            )}
          </div>
          <p className="result-text">“{prediction.text}”</p>
        </div>
      )}
    </div>
  )
}

export default SentimentAnalyzer
