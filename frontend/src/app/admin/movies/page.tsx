"use client"

import { AdminGuard } from '@/components/AdminGuard'
import { AdminMovieList } from '@/components/AdminMovieList'

export default function AdminMoviesPage() {
  return (
    <AdminGuard>
      <AdminMovieList
        limit={20}
        offset={0}
        onEdit={() => {}}
        onDelete={async () => {}}
      />
    </AdminGuard>
  )
}
