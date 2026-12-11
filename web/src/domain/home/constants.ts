export const HOMEPAGE_MENUS = [
  {
    label: 'Gempa',
    icon: 'la-dot-circle',
    url: '/eq-view',
    live: true,
    image: '/screenshots/eq-view.webp',
    description: 'Pantau gempa terbaru secara langsung atau telusuri riwayat kejadian.'
  },
  {
    label: 'Stasiun',
    icon: 'ri-base-station-line',
    url: '/station-view',
    live: true,
    description: 'Kelola status jaringan stasiun dan lihat aktivitas terkini.',
    image: '/screenshots/station-view.webp'
  },
  {
    label: 'Trace',
    icon: 'wi-earthquake',
    url: '/trace-view',
    live: true,
    description: 'Pilih stasiun dan amati data gelombang seismik yang masuk secara real-time.',
    image: '/screenshots/trace-view.webp'
  },
  {
    label: 'Origin Locator',
    icon: 'bi-pin-angle',
    url: '/origin-locator-view/events',
    live: false,
    description: 'Analisis kejadian secara interaktif, koreksi fase, lalu commit hasilnya.',
    image: '/screenshots/origin-locator-view.webp'
  },
  {
    label: 'Pengaturan',
    icon: 'md-settings',
    url: '/config/plan',
    live: false,
    description: 'Kelola plan, anggota, stasiun, dan pipeline AI pendeteksi gempa.',
    image: '/screenshots/config-view.webp'
  }
]
