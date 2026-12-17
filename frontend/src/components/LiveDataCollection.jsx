import { useCallback, useEffect, useState } from 'react'
import { apiClient, getApiErrorMessage } from '../api/client'

function formatDate(value) {
  if (!value) return 'Unknown'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Unknown'
    : date.toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
      })
}

function LiveDataCollection() {
  const [query, setQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [collectedPosts, setCollectedPosts] = useState([])
  const [status, setStatus] = useState(null)
  const [stats, setStats] = useState(null)
  const [nextCursor, setNextCursor] = useState(null)
  const [searchPerformed, setSearchPerformed] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [collecting, setCollecting] = useState(false)

  const loadDashboardData = useCallback(async () => {
    try {
      const [postsResponse, statusResponse, statsResponse] = await Promise.all([
        apiClient.get('/api/bluesky/posts', { params: { limit: 50 } }),
        apiClient.get('/api/bluesky/status'),
        apiClient.get('/api/bluesky/stats'),
      ])
      setCollectedPosts(postsResponse.data)
      setStatus(statusResponse.data)
      setStats(statsResponse.data)
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    }
  }, [])

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadDashboardData()
    }, 0)
    return () => window.clearTimeout(timeoutId)
  }, [loadDashboardData])

  async function handleSearch(event) {
    event.preventDefault()
    if (!query.trim()) {
      setError('Enter a keyword or hashtag to search.')
      return
    }

    setLoading(true)
    setError('')
    try {
      const response = await apiClient.get('/api/bluesky/search', {
        params: { query: query.trim(), limit: 25 },
      })
      setSearchPerformed(true)
      setSearchResults(response.data.posts)
      setNextCursor(response.data.cursor)
    } catch (requestError) {
      setSearchResults([])
      setNextCursor(null)
      setSearchPerformed(true)
      setError(getApiErrorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }

  async function handleCollect() {
    if (!query.trim()) {
      setError('Enter a keyword or hashtag before collecting.')
      return
    }

    setCollecting(true)
    setError('')
    try {
      await apiClient.post('/api/bluesky/collect', {
        query: query.trim(),
        limit: 25,
        cursor: nextCursor,
      })
      await loadDashboardData()
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
      await loadDashboardData()
    } finally {
      setCollecting(false)
    }
  }

  return (
    <div className="live-data-card">
      <form className="live-search-form" onSubmit={handleSearch}>
        <label className="field-label" htmlFor="bluesky-query">
          Keyword or hashtag
        </label>
        <div className="live-search-row">
          <input
            id="bluesky-query"
            className="live-search-input"
            type="text"
            maxLength="200"
            placeholder="Example: climate, #opensource"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            disabled={loading || collecting}
          />
          <button
            className="primary-button"
            type="submit"
            disabled={loading || collecting || !query.trim()}
          >
            {loading ? 'Searching…' : 'Search'}
          </button>
          <button
            className="quiet-button live-collect-button"
            type="button"
            onClick={() => void handleCollect()}
            disabled={collecting || loading || !query.trim()}
          >
            {collecting ? 'Collecting…' : 'Collect posts'}
          </button>
        </div>
      </form>

      {error && (
        <div className="notice notice-error live-notice" role="alert">
          {error}
        </div>
      )}

      <div className="live-summary-grid">
        <div className="live-summary-item">
          <span>Collected posts</span>
          <strong>{stats?.total_posts ?? 0}</strong>
        </div>
        <div className="live-summary-item">
          <span>Collection runs</span>
          <strong>{stats?.collection_runs ?? 0}</strong>
        </div>
        <div className="live-summary-item">
          <span>Latest status</span>
          <strong>{status?.status || 'No runs yet'}</strong>
        </div>
      </div>

      {searchResults.length > 0 && (
        <div className="live-preview">
          <div className="history-toolbar">
            <div>
              <h3>Search preview</h3>
              <p>{searchResults.length} public post(s) found</p>
            </div>
          </div>
          <div className="table-scroll">
            <table className="history-table live-table">
              <thead>
                <tr>
                  <th scope="col">Text</th>
                  <th scope="col">Author</th>
                  <th scope="col">Engagement</th>
                  <th scope="col">Created</th>
                </tr>
              </thead>
              <tbody>
                {searchResults.map((post) => (
                  <tr key={post.uri}>
                    <td className="history-text" title={post.text}>{post.text}</td>
                    <td title={post.author_hash}>
                      #{post.author_hash.slice(0, 8)}
                    </td>
                    <td>
                      ♥ {post.like_count} · ↻ {post.repost_count} · ↩ {post.reply_count}
                    </td>
                    <td className="history-date">{formatDate(post.post_created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {searchPerformed && searchResults.length === 0 && !error && (
        <div className="history-empty live-no-results">
          <span className="empty-chart-icon" aria-hidden="true">◎</span>
          <p className="empty-title">No posts found</p>
          <p>Try another keyword or hashtag.</p>
        </div>
      )}

      <div className="live-history">
        <div className="history-toolbar">
          <div>
            <h3>Collected posts</h3>
            <p>Latest 50 posts stored from Bluesky</p>
          </div>
          <button
            className="quiet-button"
            type="button"
            onClick={() => void loadDashboardData()}
            disabled={loading || collecting}
          >
            Refresh
          </button>
        </div>
        {collectedPosts.length === 0 ? (
          <div className="history-empty">
            <span className="empty-chart-icon" aria-hidden="true">◎</span>
            <p className="empty-title">No Bluesky posts collected yet</p>
            <p>Search and collect a public post to begin.</p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="history-table live-table">
              <thead>
                <tr>
                  <th scope="col">Text</th>
                  <th scope="col">Sentiment</th>
                  <th scope="col">Engagement</th>
                  <th scope="col">Collected</th>
                </tr>
              </thead>
              <tbody>
                {collectedPosts.map((post) => (
                  <tr key={post.post_id}>
                    <td className="history-text" title={post.text}>{post.text}</td>
                    <td>
                      <span className={`sentiment-badge ${post.sentiment}`}>
                        <span className="sentiment-dot" />
                        {post.sentiment}
                      </span>
                    </td>
                    <td>
                      ♥ {post.like_count} · ↻ {post.repost_count} · ↩ {post.reply_count}
                    </td>
                    <td className="history-date">{formatDate(post.collected_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

export default LiveDataCollection
