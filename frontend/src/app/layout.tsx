import type { Metadata } from 'next'
import { Providers } from '@/components/Providers'
import { NavMenu } from '@/components/NavMenu'
import '@/app/globals.css'

export const metadata: Metadata = {
  title: 'Cine Platform V2',
  description: 'Plataforma de streaming de películas',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <Providers>
      <html lang="es">
        <body className="bg-cine-primary text-cine-secondary min-h-screen">
          <NavMenu />
          <main className="pt-20">{children}</main>
        </body>
      </html>
    </Providers>
  )
}
