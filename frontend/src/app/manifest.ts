import type { MetadataRoute } from 'next'

const BACKGROUND = '#0f0f0f'

/** Instalada en el móvil, la aplicación se queda siempre en vertical. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: 'Cine Platform V2',
    short_name: 'Cine',
    start_url: '/',
    display: 'standalone',
    orientation: 'portrait',
    background_color: BACKGROUND,
    theme_color: BACKGROUND,
    icons: [
      { src: '/images/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/images/icon-512.png', sizes: '512x512', type: 'image/png' },
      { src: '/images/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
    ],
  }
}
