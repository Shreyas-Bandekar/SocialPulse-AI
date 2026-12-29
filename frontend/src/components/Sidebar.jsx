import { navigationItems } from '../navigation'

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
          <small>ENVIRONMENTAL AI</small>
        </span>
      </a>

      <div className="sidebar-label">ENVIRONMENTAL ANALYTICS</div>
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
        <p>Research platform status</p>
        <span>Analysis models are not configured</span>
      </div>
    </aside>
  )
}

export default Sidebar
