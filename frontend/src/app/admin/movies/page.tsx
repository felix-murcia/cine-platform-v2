"use client"

import { AdminGuard } from '@/components/AdminGuard'
import { AdminMovieList } from '@/components/AdminMovieList'

export default function AdminMoviesPage() {
  return (
    <AdminGuard>
      <AdminMovieList />
    </AdminGuard>
  )
}
