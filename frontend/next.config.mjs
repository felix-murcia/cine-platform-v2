/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: ['images.weserv.nl', 'm.media-amazon.com'],
  },
  allowedDevOrigins: ['http://localhost:3000', 'http://localhost:3003', 'http://100.91.167.17:3003', '100.91.167.17'],
  assetPrefix: '',  // use relative paths for all assets
  devIndicators: {
    position: 'bottom-right',
  },
}

export default nextConfig