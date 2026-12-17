const navigationItems = [
  { id: 'overview', label: 'Overview', symbol: '◫' },
  { id: 'analyzer', label: 'Sentiment analyzer', symbol: '✳' },
  { id: 'analytics', label: 'Analytics', symbol: '▥' },
  { id: 'history', label: 'History', symbol: '◷' },
  { id: 'live-data', label: 'Live data collection', symbol: '◎' },
]

function Sidebar({ activeSection, onNavigate }) {
  return (
    <aside className="sidebar">
      <a
        className="brand"
        href="#overview"
        onClick={() => onNavigate('overview')}
        aria-label="SocialPulse AI home"
      >
        <span className="brand-mark" aria-hidden="true">
          <span />
          <span />
          <span />
        </span>
        <span className="brand-name">
          SocialPulse
          <small>AI INSIGHTS</small>
        </span>
      </a>

      <div className="sidebar-label">WORKSPACE</div>
      <nav className="sidebar-nav" aria-label="Dashboard sections">
        {navigationItems.map((item) => (
          <a
            key={item.id}
            className={`nav-link ${activeSection === item.id ? 'active' : ''}`}
            href={`#${item.id}`}
            onClick={() => onNavigate(item.id)}
            aria-current={activeSection === item.id ? 'page' : undefined}
          >
            <span className="nav-symbol" aria-hidden="true">
              {item.symbol}
            </span>
            {item.label}
          </a>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-footer-icon" aria-hidden="true">
          ✦
        </div>
        <p>Meaning behind the mentions.</p>
        <span>Optimized LinearSVC model</span>
      </div>
    </aside>
  )
}

export default Sidebar
