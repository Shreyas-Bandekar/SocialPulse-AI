import { useCallback, useEffect, useState } from 'react'
import { apiClient, getApiErrorMessage } from './api/client'
import './App.css'
import BlueskyExplorer from './components/BlueskyExplorer'
import Sidebar from './components/Sidebar'
import { getNavigationSection } from './navigation'

const analysisModules = [
  {
    title: 'Environmental hazard detection',
    description: 'Text-based identification of environmental incidents.',
  },
  {
    title: 'Image analysis',
    description: 'Visual evidence analysis for environmental hazards.',
  },
  {
    title: 'Multimodal analysis',
    description: 'Combined interpretation of post text and images.',
  },
  {
    title: 'Public sentiment',
    description: 'Reactions and concerns related to environmental incidents.',
  },
]

function App() {
  const [activeSection, setActiveSection] = useState(() =>
    getNavigationSection(window.location.hash)
  )
  const [health, setHealth] = useState(null)
  const [healthError, setHealthError] = useState('')
  const [healthLoading, setHealthLoading] = useState(true)

  useEffect(() => {
    function handleHashChange() {
      setActiveSection(getNavigationSection(window.location.hash))
    }
    window.addEventListener('hashchange', handleHashChange)
    return () => window.removeEventListener('hashchange', handleHashChange)
  }, [])

  const loadHealth = useCallback(async () => {
    try {
      const response = await apiClient.get('/health')
      setHealth(response.data)
    } catch (error) {
      setHealth(null)
      setHealthError(getApiErrorMessage(error))
    } finally {
      setHealthLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true

    async function fetchInitialHealth() {
      try {
        const response = await apiClient.get('/health')
        if (active) {
          setHealth(response.data)
        }
      } catch (error) {
        if (active) {
          setHealth(null)
          setHealthError(getApiErrorMessage(error))
        }
      } finally {
        if (active) {
          setHealthLoading(false)
        }
      }
    }

    void fetchInitialHealth()
    return () => {
      active = false
    }
  }, [])

  function navigateToSection(section) {
    const navigationSection = getNavigationSection(`#${section}`)
    setActiveSection(navigationSection)
    window.location.hash = navigationSection
  }

  function retryHealth() {
    setHealthLoading(true)
    setHealthError('')
    void loadHealth()
  }

  const connectionLabel = healthLoading
    ? 'Checking API'
    : health
      ? health.database_connected
        ? 'API and PostgreSQL connected'
        : 'API connected · PostgreSQL unavailable'
      : 'API unavailable'

  return (
    <div className="app-shell">
      <Sidebar
        activeSection={activeSection}
        onNavigate={navigateToSection}
      />
      <div className="dashboard-shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">SOCIALPULSE AI / ENVIRONMENTAL ANALYTICS</p>
            <h1 className="topbar-title">Environmental social pulse</h1>
          </div>
          <div className="topbar-status" title={healthError}>
            <span
              className={`status-dot ${health ? 'is-online' : 'is-offline'}`}
              aria-hidden="true"
            />
            <span>{connectionLabel}</span>
          </div>
        </header>

        <main className="dashboard-main">
          {healthError && (
            <div className="notice notice-error" role="alert">
              <span>{healthError}</span>
              <button type="button" onClick={retryHealth}>
                Retry
              </button>
            </div>
          )}

          {activeSection === 'posts' ? (
            <BlueskyExplorer />
          ) : (
            <>
              <section className="overview-hero">
                <p className="eyebrow">RESEARCH PLATFORM</p>
                <h2>Social media analytics for environmental awareness</h2>
                <p>
                  Search public posts for environmental topics. Hazard,
                  image, multimodal, and sentiment analysis will be added
                  after the research datasets and models are available.
                </p>
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => navigateToSection('posts')}
                >
                  Explore public posts <span aria-hidden="true">→</span>
                </button>
              </section>

              <section className="dashboard-section" aria-labelledby="status-title">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">IMPLEMENTATION STATUS</p>
                    <h2 id="status-title">Analysis capabilities</h2>
                    <p className="section-description">
                      No model predictions or environmental statistics are
                      displayed until the corresponding analysis is implemented.
                    </p>
                  </div>
                </div>
                <div className="module-grid">
                  {analysisModules.map((module) => (
                    <article className="module-card" key={module.title}>
                      <div className="module-card-heading">
                        <h3>{module.title}</h3>
                        <span className="module-status">Planned</span>
                      </div>
                      <p>{module.description}</p>
                    </article>
                  ))}
                </div>
              </section>

              <section className="dashboard-section">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">AVAILABLE NOW</p>
                    <h2>Public post search</h2>
                    <p className="section-description">
                      Search Bluesky posts by a topic or incident keyword.
                    </p>
                  </div>
                </div>
                <BlueskyExplorer />
              </section>
            </>
          )}

          <footer className="page-footer">
            <span>SocialPulse AI</span>
            <span>Environmental hazard detection and public sentiment research</span>
          </footer>
        </main>
      </div>
    </div>
  )
}

export default App
