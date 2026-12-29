export const navigationItems = [
  { id: 'overview', label: 'Overview', symbol: '◫' },
  { id: 'posts', label: 'Post explorer', symbol: '◎' },
]

export function getNavigationSection(hash) {
  const section = hash.replace(/^#\/?/, '')
  return navigationItems.some((item) => item.id === section)
    ? section
    : navigationItems[0].id
}
