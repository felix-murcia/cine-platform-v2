import type { Metadata } from 'next';

import '@/app/globals.css';
import '@/app/play.css';

export const metadata: Metadata = {
  title: 'Cine Platform V2',
  description:
    'Plataforma de streaming de cine: catálogo, reproducción, favoritos e historial.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es" className="dark-mode">
      <head>
        <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        {/* El layout raíz de App Router aplica a todas las páginas. */}
        {/* eslint-disable-next-line @next/next/no-page-custom-font */}
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,600;0,700;1,400&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="dark-mode">
        {children}
      </body>
    </html>
  );
}
