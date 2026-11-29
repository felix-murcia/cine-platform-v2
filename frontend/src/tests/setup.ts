import '@testing-library/jest-dom'
// Direcciones obligatorias (ADR-032): valores fijos para los tests.
process.env.BACKEND_URL ??= 'http://localhost:5000'
process.env.NEXT_PUBLIC_QR_API_URL ??= 'https://api.qrserver.com/v1/create-qr-code/'
process.env.NEXT_PUBLIC_VIDEO_EMBED_URL ??= 'https://www.youtube.com/embed'

