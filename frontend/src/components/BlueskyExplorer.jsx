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
  const [queryInput, setQueryInput] = useState('environment')
  const [activeQuery, setActiveQuery] = useState('environment')
  const [posts, setPosts] = useState([])
  const [cursor, setCursor] = useState(null)
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const postsRef = useRef([])
  const requestId = useRef(0)
  const activeRequest = useRef(null)

  const loadPosts = useCallback(async (query, nextCursor = null, append = false) => {
    activeRequest.current?.abort()
    const controller = new AbortController()
    activeRequest.current = controller
    const currentRequestId = ++requestId.current

    try {
      const response = await apiClient.get('/api/bluesky/search', {
        signal: controller.signal,
        params: {
          query,
          limit: 25,
          ...(nextCursor !== null ? { cursor: nextCursor } : {}),
        },
      })
      if (currentRequestId !== requestId.current) return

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
    } catch (requestError) {
      if (currentRequestId !== requestId.current) return
      setError(getApiErrorMessage(requestError))
    } finally {
      if (currentRequestId === requestId.current) {
        activeRequest.current = null
        setLoading(false)
        setLoadingMore(false)
      }
    }
  }, [])

  useEffect(() => {
    void loadPosts('environment')
    return () => {
      requestId.current += 1
      activeRequest.current?.abort()
    }
  }, [loadPosts])

  function submitSearch(event) {
    event.preventDefault()
    const normalizedQuery = queryInput.trim()
    if (!normalizedQuery) {
      setError('Enter an environmental topic or incident keyword.')
      return
    }
    setActiveQuery(normalizedQuery)
    postsRef.current = []
    setPosts([])
    setCursor(null)
    setHasMore(false)
    setError('')
    setLoading(true)
    void loadPosts(normalizedQuery)
  }

  function retrySearch() {
    setError('')
    setLoading(true)
    void loadPosts(activeQuery)
  }

  function loadMorePosts() {
    setError('')
    setLoadingMore(true)
    void loadPosts(activeQuery, cursor, true)
  }

  const sortedPosts = [...posts].sort((first, second) => {
    const firstTime = first.post_created_at
      ? new Date(first.post_created_at).getTime()
      : 0
    const secondTime = second.post_created_at
      ? new Date(second.post_created_at).getTime()
      : 0
    return secondTime - firstTime
  })

  return (
    <section className="post-explorer" aria-label="Public post search">
      <div className="post-search-panel">
        <form onSubmit={submitSearch}>
          <label className="field-label" htmlFor="environment-query">
            Environmental topic or incident
          </label>
          <div className="post-search-row">
            <input
              id="environment-query"
              className="post-search-input"
              value={queryInput}
              onChange={(event) => setQueryInput(event.target.value)}
              placeholder="For example, flooding, wildfire, or air pollution"
              maxLength={200}
              disabled={loading || loadingMore}
            />
            <button
              className="primary-button"
              type="submit"
              disabled={loading || loadingMore || !queryInput.trim()}
            >
              {loading ? 'Searching…' : 'Search posts'}
            </button>
          </div>
        </form>
        <p className="analysis-disclaimer">
          Search returns post text and metadata only. It does not detect hazards
          or provide sentiment, image, or multimodal predictions.
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          <span>{error}</span>
          <button
            type="button"
            onClick={retrySearch}
            disabled={loading || loadingMore}
          >
            Retry search
          </button>
        </div>
      )}

      <div className="post-results-heading">
        <div>
          <h3>Search results</h3>
          <p>
            {posts.length} {posts.length === 1 ? 'post' : 'posts'} for “{activeQuery}”
          </p>
        </div>
      </div>

      {loading ? (
        <div className="post-feed" aria-busy="true">
          {[1, 2, 3].map((item) => (
            <div className="post-card post-skeleton" key={item} />
          ))}
        </div>
      ) : sortedPosts.length === 0 ? (
        <div className="post-empty">
          <span aria-hidden="true">◎</span>
          <h3>{error ? 'Search unavailable' : 'No posts found'}</h3>
          <p>
            {error
              ? 'Check the API connection and retry your search.'
              : 'Try a different environmental topic or incident keyword.'}
          </p>
        </div>
      ) : (
        <div className="post-feed">
          {sortedPosts.map((post) => (
            <article className="post-card" key={post.uri}>
              <div className="post-author">
                <span className="post-avatar" aria-hidden="true">
                  {(post.author_display_name || post.author_handle || 'B')[0].toUpperCase()}
                </span>
                <div>
                  <strong>
                    {post.author_display_name || post.author_handle || 'Bluesky user'}
                  </strong>
                  {post.author_handle && <span>@{post.author_handle.replace(/^@/, '')}</span>}
                </div>
              </div>
              <p className="post-text">{post.text}</p>
              <footer className="post-meta">
                <time>{formatDate(post.post_created_at)}</time>
                <span>{post.like_count} likes</span>
                <span>{post.repost_count} reposts</span>
                <span>{post.reply_count} replies</span>
                {post.language && <span>{post.language}</span>}
              </footer>
            </article>
          ))}
        </div>
      )}

      {hasMore && (
        <button
          className="quiet-button load-more-button"
          type="button"
          onClick={loadMorePosts}
          disabled={loading || loadingMore || !cursor}
        >
          {loadingMore ? 'Loading more…' : 'Load more posts'}
        </button>
      )}
    </section>
  )
}

export default BlueskyExplorer
