// Las direcciones solo viven en el entorno (ADR-032): sin ellas no se arranca.
const required = [
  'BACKEND_URL',
  'IMAGE_REMOTE_HOSTS',
  'NEXT_PUBLIC_QR_API_URL',
  'NEXT_PUBLIC_VIDEO_EMBED_URL',
  'FONTS_STYLESHEET_URL',
  'FONTS_FILES_ORIGIN',
]
const missing = required.filter((name) => !process.env[name])
if (missing.length) {
  throw new Error(`Faltan variables de entorno: ${missing.join(', ')}`)
}

const list = (value) => (value ?? '').split(',').filter(Boolean)

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: list(process.env.IMAGE_REMOTE_HOSTS),
  },
  allowedDevOrigins: list(process.env.ALLOWED_DEV_ORIGINS),
  assetPrefix: '',  // use relative paths for all assets
  devIndicators: {
    position: 'bottom-right',
  },
}

export default nextConfig