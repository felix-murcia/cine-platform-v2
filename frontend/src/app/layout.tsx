import type { Metadata } from 'next'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from '@/lib/queryClient'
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
    <QueryClientProvider client={queryClient}>
      <html lang="es">
        <body>{children}</body>
      </html>
    </QueryClientProvider>
  )
}
