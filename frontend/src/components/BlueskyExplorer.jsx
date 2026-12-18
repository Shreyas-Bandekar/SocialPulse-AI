import { useCallback, useEffect, useRef, useState } from 'react'
import { apiClient, getApiErrorMessage } from '../api/client'

function getFeedErrorMessage(error) {
  const status = error.response?.status
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (status === 429) return 'Bluesky is rate limiting requests. Refresh the feed after waiting before continuing.'
  if (status === 403) return 'Bluesky denied access to public search. Try again later or use another search.'
  if (status === 400) return 'Bluesky rejected this pagination cursor. Refresh the feed to restart pagination.'
  if (status === 502 || status === 503 || status === 504) {
    return 'Bluesky is temporarily unavailable. Refresh the feed to try again.'
  }
  if (!error.response) return 'Could not connect to Bluesky. Check the SocialPulse API and try again.'
  return getApiErrorMessage(error)
}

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
  const [hasMore, setHasMore] = useState(false)
  const [paginationFailed, setPaginationFailed] = useState(false)
  const [feedLoadFailed, setFeedLoadFailed] = useState(false)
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
  const activeQueryRef = useRef('python')
  const postsRef = useRef([])
  const feedRequestId = useRef(0)
  const activeFeedRequest = useRef(null)
  const loadMoreInProgress = useRef(false)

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
    requestId,
    signal,
  }) => {
    const response = await apiClient.get('/api/bluesky/feed', {
      signal,
      params: {
        query,
        limit: 25,
        ...(nextCursor !== null ? { cursor: nextCursor } : {}),
      },
    })

    if (requestId !== feedRequestId.current) return null

    const incomingPosts = response.data.posts
    const currentPosts = append ? postsRef.current : []
    const knownUris = new Set(currentPosts.map((post) => post.uri))
    const uniqueIncoming = incomingPosts.filter((post) => {
      if (knownUris.has(post.uri)) return false
      knownUris.add(post.uri)
      return true
    })
    const nextPosts = append
      ? [...currentPosts, ...uniqueIncoming]
      : uniqueIncoming
    postsRef.current = nextPosts
    setPosts(nextPosts)
    setCursor(response.data.cursor ?? null)
    setHasMore(response.data.has_more ?? Boolean(response.data.cursor))
    setPaginationFailed(false)
    setFeedLoadFailed(false)
    setFetchedCount((count) => append ? count + uniqueIncoming.length : uniqueIncoming.length)
    setLastRefreshed(new Date())
    return response.data
  }, [])

  const refreshFeed = useCallback(async (query) => {
    const searchQuery = query ?? activeQueryRef.current
    activeFeedRequest.current?.abort()
    const requestId = ++feedRequestId.current
    const controller = new AbortController()
    activeFeedRequest.current = controller
    loadMoreInProgress.current = false
    setLoadingMore(false)
    postsRef.current = []
    setPosts([])
    setCursor(null)
    setHasMore(false)
    setPaginationFailed(false)
    setFetchedCount(0)
    setLoading(true)
    setFeedLoadFailed(false)
    setError('')
    setStatusMessage('')
    setSelectedUris([])
    try {
      const result = await fetchFeed({
        query: searchQuery,
        nextCursor: null,
        append: false,
        requestId,
        signal: controller.signal,
      })
      if (!result || requestId !== feedRequestId.current) return
      setStatusMessage('Fresh public posts fetched from Bluesky.')
      await loadCollectedCount()
    } catch (requestError) {
      if (requestId !== feedRequestId.current) return
      setFeedLoadFailed(true)
      setError(getFeedErrorMessage(requestError))
    } finally {
      if (requestId === feedRequestId.current) {
        setLoading(false)
        activeFeedRequest.current = null
      }
    }
  }, [fetchFeed, loadCollectedCount])

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void refreshFeed('python')
    }, 0)
    return () => {
      window.clearTimeout(timeoutId)
      feedRequestId.current += 1
      activeFeedRequest.current?.abort()
    }
  }, [refreshFeed])

  function submitSearch(event) {
    event.preventDefault()
    const normalizedQuery = queryInput.trim()
    if (!normalizedQuery) {
      setError('Enter a keyword or hashtag to search.')
      return
    }
    activeQueryRef.current = normalizedQuery
    setActiveQuery(normalizedQuery)
    void refreshFeed(normalizedQuery)
  }

  async function handleLoadMore() {
    if (
      !hasMore
      || !cursor
      || paginationFailed
      || loadMoreInProgress.current
      || loadingMore
      || loading
    ) return
    loadMoreInProgress.current = true
    const requestId = feedRequestId.current
    const usedCursor = cursor
    const controller = new AbortController()
    activeFeedRequest.current = controller
    setCursor(null)
    setLoadingMore(true)
    setError('')
    try {
      const result = await fetchFeed({
        query: activeQuery,
        nextCursor: usedCursor,
        append: true,
        requestId,
        signal: controller.signal,
      })
      if (!result || requestId !== feedRequestId.current) return
      if (result.cursor === usedCursor) {
        setCursor(null)
        setHasMore(result.has_more ?? true)
        setPaginationFailed(true)
        setError('Bluesky returned the same page cursor. Refresh the feed to restart pagination.')
      }
    } catch (requestError) {
      if (requestId !== feedRequestId.current) return
      setPaginationFailed(true)
      setError(getFeedErrorMessage(requestError))
    } finally {
      if (requestId === feedRequestId.current) {
        loadMoreInProgress.current = false
        activeFeedRequest.current = null
        setLoadingMore(false)
      }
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

      {error && (
        <div className="notice notice-error bluesky-notice" role="alert">
          <span>{error}</span>
          <button
            className="quiet-button"
            type="button"
            onClick={() => void refreshFeed(activeQuery)}
            disabled={loading || loadingMore || collecting}
          >
            Refresh feed
          </button>
        </div>
      )}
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
          <p>
            {feedLoadFailed
              ? 'The feed could not be loaded. Refresh to try again.'
              : posts.length === 0
                ? 'Try another keyword or hashtag.'
                : 'No posts match this sentiment filter.'}
          </p>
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

      {hasMore && (
        <button
          className="bluesky-load-more quiet-button"
          type="button"
          onClick={() => void handleLoadMore()}
          disabled={loadingMore || loading || paginationFailed || !cursor}
        >
          {loadingMore
            ? 'Loading more…'
            : paginationFailed
              ? 'Refresh feed to continue'
              : 'Load more'}
        </button>
      )}
      {posts.length > 0 && !hasMore && (
        <p className="bluesky-no-more" role="status">No additional posts.</p>
      )}
    </div>
  )
}

export default BlueskyExplorer
