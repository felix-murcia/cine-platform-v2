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
        <link rel="preconnect" href={new URL(process.env.FONTS_STYLESHEET_URL!).origin} />
        <link rel="preconnect" href={process.env.FONTS_FILES_ORIGIN} crossOrigin="anonymous" />
        {/* El layout raíz de App Router aplica a todas las páginas. */}
        {/* eslint-disable-next-line @next/next/no-page-custom-font */}
        <link
          href={process.env.FONTS_STYLESHEET_URL}
          rel="stylesheet"
        />
      </head>
      <body className="dark-mode">
        {children}
      </body>
    </html>
  );
}
