"use client"

export const dynamic = 'force-dynamic'
import { MovieCreateForm } from '@/components/MovieCreateForm'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

export default function CreateMoviePage() {
  const router = useRouter()

  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Películas</span>
          <h1 className="page-heading">Nueva Película</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <Link
            href="/admin/movies"
            className="text-cine-secondary-70 hover:text-cine-accent underline inline-block"
          >
            ← Volver al listado
          </Link>
        </div>
      </div>

      <MovieCreateForm onSuccess={() => router.push('/admin/movies')} />
    </div>
  )
}
