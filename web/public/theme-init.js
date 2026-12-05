// Apply the saved theme before the app loads to avoid a flash (see src/hooks/use-theme.ts).
;(function () {
  try {
    var p = localStorage.getItem('seisra-theme') || 'system'
    var dark = p === 'dark' || (p === 'system' && matchMedia('(prefers-color-scheme: dark)').matches)
    document.documentElement.dataset.theme = dark ? 'seisra-dark' : 'seisra'
  } catch (e) {}
})()
