import { useCallback, useEffect, useRef, useState } from 'react'
import { apiClient, getApiErrorMessage } from '../api/client'

function formatDate(value) {
  if (!value) return 'Time unavailable'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Time unavailable'
    : date.toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
      })
}

function BlueskyExplorer() {
  const [queryInput, setQueryInput] = useState('python')
  const [activeQuery, setActiveQuery] = useState('python')
  const [posts, setPosts] = useState([])
  const [cursor, setCursor] = useState(null)
  const [sentimentFilter, setSentimentFilter] = useState('all')
  const [sortOrder, setSortOrder] = useState('newest')
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [collecting, setCollecting] = useState(false)
  const [selectedUris, setSelectedUris] = useState([])
  const [error, setError] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [lastRefreshed, setLastRefreshed] = useState(null)
  const [fetchedCount, setFetchedCount] = useState(0)
  const [collectedCount, setCollectedCount] = useState(0)
  const refreshInProgress = useRef(false)

  const loadCollectedCount = useCallback(async () => {
    try {
      const response = await apiClient.get('/api/bluesky/stats')
      setCollectedCount(response.data.total_posts)
    } catch {
      // The feed remains usable if collection statistics are unavailable.
    }
  }, [])

  const fetchFeed = useCallback(async ({
    query,
    nextCursor = null,
    append = false,
  }) => {
    const response = await apiClient.get('/api/bluesky/feed', {
      params: {
        query,
        limit: 25,
        ...(nextCursor ? { cursor: nextCursor } : {}),
      },
    })

    setPosts((currentPosts) => {
      const combined = append ? [...currentPosts, ...response.data.posts] : response.data.posts
      const uniqueByUri = new Map(combined.map((post) => [post.uri, post]))
      return Array.from(uniqueByUri.values())
    })
    setCursor(response.data.cursor)
    setFetchedCount((count) => append ? count + response.data.posts.length : response.data.posts.length)
    setLastRefreshed(new Date())
  }, [])

  const refreshFeed = useCallback(async (query = activeQuery) => {
    if (refreshInProgress.current) return
    refreshInProgress.current = true
    setLoading(true)
    setError('')
    setStatusMessage('')
    setSelectedUris([])
    try {
      await fetchFeed({ query, nextCursor: null, append: false })
      setStatusMessage('Fresh public posts fetched from Bluesky.')
      await loadCollectedCount()
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setLoading(false)
      refreshInProgress.current = false
    }
  }, [activeQuery, fetchFeed, loadCollectedCount])

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void refreshFeed()
    }, 0)
    return () => window.clearTimeout(timeoutId)
  }, [refreshFeed]) // Refresh when the active search query changes.

  function submitSearch(event) {
    event.preventDefault()
    const normalizedQuery = queryInput.trim()
    if (!normalizedQuery) {
      setError('Enter a keyword or hashtag to search.')
      return
    }
    setActiveQuery(normalizedQuery)
  }

  async function handleLoadMore() {
    if (!cursor || loadingMore || loading) return
    setLoadingMore(true)
    setError('')
    try {
      await fetchFeed({
        query: activeQuery,
        nextCursor: cursor,
        append: true,
      })
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setLoadingMore(false)
    }
  }

  function toggleSelected(uri) {
    setSelectedUris((current) =>
      current.includes(uri)
        ? current.filter((item) => item !== uri)
        : [...current, uri]
    )
  }

  async function handleCollect() {
    const postsToCollect = posts.filter((post) => selectedUris.includes(post.uri))
    if (postsToCollect.length === 0) {
      setError('Select at least one post to collect.')
      return
    }
    setCollecting(true)
    setError('')
    setStatusMessage('')
    try {
      const response = await apiClient.post('/api/bluesky/collect', {
        query: activeQuery,
        limit: 100,
        uris: postsToCollect.map((post) => post.uri),
        posts: postsToCollect.map((post) => ({
          uri: post.uri,
          cid: post.cid,
          text: post.text,
          author_hash: post.author_hash,
          post_created_at: post.post_created_at,
          like_count: post.like_count,
          repost_count: post.repost_count,
          reply_count: post.reply_count,
          language: post.language,
        })),
      })
      setStatusMessage(
        `${response.data.collected_count} newly saved · ${response.data.duplicate_count} already collected`
      )
      setPosts((current) =>
        current.map((post) =>
          selectedUris.includes(post.uri)
            ? { ...post, collected: true }
            : post
        )
      )
      setSelectedUris([])
      await loadCollectedCount()
    } catch (requestError) {
      setError(getApiErrorMessage(requestError))
    } finally {
      setCollecting(false)
    }
  }

  const filteredPosts = posts
    .filter((post) => sentimentFilter === 'all' || post.sentiment === sentimentFilter)
    .sort((a, b) => {
      const aTime = a.post_created_at ? new Date(a.post_created_at).getTime() : 0
      const bTime = b.post_created_at ? new Date(b.post_created_at).getTime() : 0
      return sortOrder === 'oldest' ? aTime - bTime : bTime - aTime
    })

  return (
    <div className="bluesky-explorer">
      <section className="bluesky-hero">
        <div>
          <p className="eyebrow">PUBLIC SOCIAL DISCOVERY</p>
          <h2>Bluesky Explorer</h2>
          <p>Search, read and analyze public posts without leaving SocialPulse AI.</p>
        </div>
        <div className="bluesky-live-status">
          <span className="status-dot is-online" aria-hidden="true" />
          <span>{lastRefreshed ? `Refreshed ${lastRefreshed.toLocaleTimeString()}` : 'Ready to refresh'}</span>
        </div>
      </section>

      <form className="bluesky-search-panel" onSubmit={submitSearch}>
        <label className="field-label" htmlFor="bluesky-explorer-query">Search public posts</label>
        <div className="bluesky-search-row">
          <input
            id="bluesky-explorer-query"
            className="bluesky-search-input"
            value={queryInput}
            onChange={(event) => setQueryInput(event.target.value)}
            placeholder="Keyword or hashtag, for example python or #opensource"
            maxLength="200"
            disabled={loading || loadingMore || collecting}
          />
          <button className="primary-button" type="submit" disabled={loading || !queryInput.trim()}>
            {loading ? 'Searching…' : 'Search'}
          </button>
          <button
            className="quiet-button"
            type="button"
            onClick={() => void refreshFeed(activeQuery)}
            disabled={loading || loadingMore || collecting}
          >
            <span aria-hidden="true">↻</span> Refresh
          </button>
        </div>
      </form>

      {error && <div className="notice notice-error bluesky-notice" role="alert">{error}</div>}
      {statusMessage && <div className="notice bluesky-status" role="status">{statusMessage}</div>}

      <div className="bluesky-toolbar">
        <div className="bluesky-summary">
          <span><strong>{fetchedCount}</strong> fetched</span>
          <span><strong>{collectedCount}</strong> collected</span>
          <span><strong>{filteredPosts.length}</strong> shown</span>
        </div>
        <div className="bluesky-controls">
          <select value={sentimentFilter} onChange={(event) => setSentimentFilter(event.target.value)} aria-label="Filter by sentiment">
            <option value="all">All sentiments</option>
            <option value="positive">Positive</option>
            <option value="neutral">Neutral</option>
            <option value="negative">Negative</option>
          </select>
          <select value={sortOrder} onChange={(event) => setSortOrder(event.target.value)} aria-label="Sort posts">
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
          </select>
          <button
            className="quiet-button"
            type="button"
            onClick={() => void handleCollect()}
            disabled={collecting || selectedUris.length === 0}
          >
            {collecting ? 'Saving…' : `Collect selected (${selectedUris.length})`}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="bluesky-feed" aria-busy="true">
          {[1, 2, 3].map((item) => <div className="bluesky-card skeleton-card" key={item} />)}
        </div>
      ) : filteredPosts.length === 0 ? (
        <div className="bluesky-empty">
          <span aria-hidden="true">◎</span>
          <h3>No posts to display</h3>
          <p>{posts.length === 0 ? 'Try another keyword or hashtag.' : 'No posts match this sentiment filter.'}</p>
        </div>
      ) : (
        <div className="bluesky-feed">
          {filteredPosts.map((post) => (
            <article className="bluesky-card" key={post.uri}>
              <div className="bluesky-card-top">
                <div className="bluesky-avatar" aria-hidden="true">
                  {(post.author_display_name || post.author_handle || 'B')[0].toUpperCase()}
                </div>
                <div className="bluesky-author">
                  <strong>{post.author_display_name || post.author_handle || `Author #${post.author_hash.slice(0, 8)}`}</strong>
                  {post.author_handle && <span>@{post.author_handle.replace(/^@/, '')}</span>}
                </div>
                <span className={`sentiment-badge ${post.sentiment || 'neutral'}`}>
                  <span className="sentiment-dot" />
                  {post.sentiment || 'neutral'}
                </span>
              </div>
              <p className="bluesky-post-text">{post.text}</p>
              <div className="bluesky-card-footer">
                <time>{formatDate(post.post_created_at)}</time>
                <div className="bluesky-engagement" aria-label="Post engagement">
                  <span>♥ {post.like_count}</span>
                  <span>↻ {post.repost_count}</span>
                  <span>↩ {post.reply_count}</span>
                </div>
              </div>
              <div className="bluesky-card-status">
                <label>
                  <input
                    type="checkbox"
                    checked={selectedUris.includes(post.uri)}
                    onChange={() => toggleSelected(post.uri)}
                    disabled={post.collected}
                  />
                  {post.collected ? 'Previously collected' : 'Select to collect'}
                </label>
                {post.language && <span>Language: {post.language}</span>}
              </div>
            </article>
          ))}
        </div>
      )}

      {cursor && (
        <button
          className="bluesky-load-more quiet-button"
          type="button"
          onClick={() => void handleLoadMore()}
          disabled={loadingMore || loading}
        >
          {loadingMore ? 'Loading more…' : 'Load more'}
        </button>
      )}
    </div>
  )
}

export default BlueskyExplorer
