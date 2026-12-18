export const navigationItems = [
  { id: 'overview', label: 'Overview', symbol: '◫' },
  { id: 'analyzer', label: 'Sentiment analyzer', symbol: '✳' },
  { id: 'analytics', label: 'Analytics', symbol: '▥' },
  { id: 'history', label: 'History', symbol: '◷' },
  { id: 'bluesky', label: 'Bluesky Explorer', symbol: '◎' },
]

export function getNavigationSection(hash) {
  const section = hash.replace(/^#\/?/, '')
  return navigationItems.some((item) => item.id === section)
    ? section
    : navigationItems[0].id
}
