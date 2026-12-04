/** A nav item is active for its whole section, e.g. /config/* or /origin-locator-view/*. */
export const isNavActive = (menuPath: string, currentPath: string) => {
  if (menuPath === '/') return currentPath === '/'
  const section = menuPath.split('/')[1]
  if (section === 'config' && currentPath.startsWith('/admin/')) return true // platform catalog lives in settings
  return currentPath === `/${section}` || currentPath.startsWith(`/${section}/`)
}
