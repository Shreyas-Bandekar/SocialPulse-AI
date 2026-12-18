import { useCallback, useEffect, useState } from 'react'
import { apiClient, getApiErrorMessage } from './api/client'
import './App.css'
import PredictionHistory from './components/PredictionHistory'
import SentimentAnalyzer from './components/SentimentAnalyzer'
import SentimentCharts from './components/SentimentCharts'
import Sidebar from './components/Sidebar'
import StatCard from './components/StatCard'
import BlueskyExplorer from './components/BlueskyExplorer'
import { getNavigationSection } from './navigation'

async function fetchStats() {
  try {
    const response = await apiClient.get('/api/sentiment/stats')
    return { data: response.data, error: '' }
  } catch (error) {
    return { data: null, error: getApiErrorMessage(error) }
  }
}

async function fetchHistory() {
  try {
    const response = await apiClient.get('/api/sentiment/history', {
      params: { limit: 50, offset: 0 },
    })
    return { data: response.data, error: '' }
  } catch (error) {
    return { data: null, error: getApiErrorMessage(error) }
  }
}

async function fetchHealth() {
  try {
    const response = await apiClient.get('/health')
    return { data: response.data, error: '' }
  } catch (error) {
    return { data: null, error: getApiErrorMessage(error) }
  }
}

function App() {
  const [activeSection, setActiveSection] = useState(() =>
    getNavigationSection(window.location.hash)
  )
  const [health, setHealth] = useState(null)
  const [healthLoading, setHealthLoading] = useState(true)
  const [healthError, setHealthError] = useState('')
  const [stats, setStats] = useState(null)
  const [history, setHistory] = useState([])
  const [statsLoading, setStatsLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(true)
  const [statsError, setStatsError] = useState('')
  const [historyError, setHistoryError] = useState('')

  useEffect(() => {
    function handleHashChange() {
      setActiveSection(getNavigationSection(window.location.hash))
    }
    window.addEventListener('hashchange', handleHashChange)
    return () => window.removeEventListener('hashchange', handleHashChange)
  }, [])

  function navigateToSection(section) {
    const navigationSection = getNavigationSection(`#${section}`)
    setActiveSection(navigationSection)
    window.location.hash = navigationSection
  }

  const loadHealth = useCallback(async () => {
    setHealthLoading(true)
    const result = await fetchHealth()
    setHealth(result.data)
    setHealthError(result.error)
    setHealthLoading(false)
  }, [])

  const loadStats = useCallback(async () => {
    setStatsLoading(true)
    setStatsError('')
    const result = await fetchStats()
    if (result.data !== null) {
      setStats(result.data)
    }
    setStatsError(result.error)
    setStatsLoading(false)
  }, [])

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true)
    setHistoryError('')
    const result = await fetchHistory()
    if (result.data !== null) {
      setHistory(result.data)
    }
    setHistoryError(result.error)
    setHistoryLoading(false)
  }, [])

  const refreshDashboard = useCallback(async () => {
    await Promise.all([loadHealth(), loadStats(), loadHistory()])
  }, [loadHealth, loadHistory, loadStats])

  useEffect(() => {
    let active = true

    async function loadInitialDashboard() {
      const [healthResult, statsResult, historyResult] = await Promise.all([
        fetchHealth(),
        fetchStats(),
        fetchHistory(),
      ])
      if (!active) {
        return
      }

      setHealth(healthResult.data)
      setHealthError(healthResult.error)
      setHealthLoading(false)
      setStats(statsResult.data)
      setStatsError(statsResult.error)
      setStatsLoading(false)
      setHistory(historyResult.data || [])
      setHistoryError(historyResult.error)
      setHistoryLoading(false)
    }

    void loadInitialDashboard()
    return () => {
      active = false
    }
  }, [])

  const healthLabel = healthLoading
    ? 'Checking API'
    : health?.status === 'ok'
      ? 'API connected'
      : health
        ? 'Backend needs attention'
        : 'API unavailable'

  const cards = [
    {
      title: 'Total predictions',
      value: stats?.total_predictions,
      note: 'All-time analyses',
      tone: 'violet',
      symbol: 'Σ',
    },
    {
      title: 'Positive',
      value: stats?.positive,
      note: 'Positive sentiment',
      tone: 'green',
      symbol: '↑',
    },
    {
      title: 'Neutral',
      value: stats?.neutral,
      note: 'Neutral sentiment',
      tone: 'amber',
      symbol: '•',
    },
    {
      title: 'Negative',
      value: stats?.negative,
      note: 'Negative sentiment',
      tone: 'rose',
      symbol: '↓',
    },
  ]

  return (
    <div className="app-shell">
      <Sidebar
        activeSection={activeSection}
        onNavigate={navigateToSection}
      />
      <div className="dashboard-shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">SOCIALPULSE AI / SENTIMENT INTELLIGENCE</p>
            <h1 className="topbar-title">Your social pulse, at a glance.</h1>
          </div>
          <div className="topbar-date" title={healthError}>
            <span
              className={`status-dot ${health?.status === 'ok' ? 'is-online' : 'is-offline'}`}
              aria-hidden="true"
            />
            <span>{healthLabel}</span>
            <span className="date-divider">·</span>
            <span>All-time view</span>
          </div>
        </header>

        <main className="dashboard-main">
          {activeSection === 'bluesky' ? (
            <BlueskyExplorer />
          ) : (
            <>
          <section id="overview" className="dashboard-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">OVERVIEW</p>
                <h2>Sentiment snapshot</h2>
                <p className="section-description">
                  A clear picture of the sentiment in analyzed posts.
                </p>
              </div>
              <button
                className="quiet-button"
                type="button"
                onClick={() => void refreshDashboard()}
                disabled={statsLoading || historyLoading}
              >
                <span aria-hidden="true">↻</span>
                Refresh data
              </button>
            </div>

            {statsError && (
              <div className="notice notice-error" role="alert">
                <span>{statsError}</span>
                <button type="button" onClick={() => void loadStats()}>
                  Retry
                </button>
              </div>
            )}

            <div className="stats-grid">
              {cards.map((card) => (
                <StatCard
                  key={card.title}
                  {...card}
                  loading={statsLoading}
                />
              ))}
            </div>
          </section>

          <section id="analyzer" className="dashboard-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">QUICK ANALYSIS</p>
                <h2>Understand the tone</h2>
                <p className="section-description">
                  Enter a post to see what the optimized model detects.
                </p>
              </div>
            </div>
            <SentimentAnalyzer onPredictionSaved={refreshDashboard} />
          </section>

          <section id="analytics" className="dashboard-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">ANALYTICS</p>
                <h2>Sentiment distribution</h2>
                <p className="section-description">
                  Prediction counts grouped by sentiment.
                </p>
              </div>
            </div>
            <SentimentCharts
              stats={stats}
              loading={statsLoading}
              error={statsError}
              onRetry={() => void loadStats()}
            />
          </section>

          <section id="history" className="dashboard-section">
            <div className="section-heading">
              <div>
                <p className="eyebrow">RECENT ACTIVITY</p>
                <h2>Prediction history</h2>
                <p className="section-description">
                  Your latest saved sentiment analyses.
                </p>
              </div>
            </div>
            <PredictionHistory
              predictions={history}
              loading={historyLoading}
              error={historyError}
              onRetry={() => void loadHistory()}
            />
          </section>

          <footer className="page-footer">
            <span>SocialPulse AI</span>
            <span>Powered by your optimized sentiment model</span>
          </footer>
            </>
          )}
        </main>
      </div>
    </div>
  )
}

export default App
