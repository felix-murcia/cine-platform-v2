"use client"

import { useState } from 'react'
import { MovieList } from '@/components/MovieList'
import { FilterBar } from '@/components/FilterBar'

export default function CatalogPage() {
  const [filters, setFilters] = useState({
    genre: '' as string,
    year: undefined as number | undefined,
    optimized_only: false as boolean,
  })

  return (
    <main className="min-h-screen bg-cine-primary text-cine-secondary">
      <section className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-cine-secondary mb-8">
          Catálogo de Películas
        </h1>
        <FilterBar
          onFilterChange={(next) => {
            setFilters((prev) => ({ ...prev, ...next }))
          }}
        />
        <MovieList
          limit={24}
          genre={filters.genre || undefined}
          year={filters.year}
          optimized_only={filters.optimized_only}
        />
      </section>
    </main>
  )
}
