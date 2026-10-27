"use client"

import { MovieCreateForm } from '@/components/MovieCreateForm'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

export default function CreateMoviePage() {
  const router = useRouter()

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-3xl font-bold text-cine-secondary">Nueva Película</h1>
        <Link
          href="/admin/movies"
          className="text-cine-secondary/70 hover:text-cine-accent underline inline-block"
        >
          ← Volver al listado
        </Link>
      </div>
      <MovieCreateForm onSuccess={() => router.push('/admin/movies')} />
    </div>
  )
}
