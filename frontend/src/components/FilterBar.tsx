"use client"

import { useState } from 'react'

interface FilterBarProps {
  onFilterChange: (filters: {
    genre?: string
    year?: number
    optimized_only?: boolean
  }) => void
}

export function FilterBar({ onFilterChange }: FilterBarProps) {
  const [genre, setGenre] = useState('')
  const [year, setYear] = useState('')
  const [optimizedOnly, setOptimizedOnly] = useState(false)

  const handleGenreChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setGenre(e.target.value)
    onFilterChange({ genre: e.target.value || undefined })
  }

  const handleYearChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setYear(e.target.value)
    const yearValue = e.target.value ? parseInt(e.target.value, 10) : undefined
    if (!isNaN(yearValue ?? 0)) {
      onFilterChange({ year: yearValue })
    }
  }

  const handleOptimizedChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setOptimizedOnly(e.target.checked)
    onFilterChange({ optimized_only: e.target.checked })
  }

  return (
    <div className="bg-cine-secondary/5 border border-cine-secondary/20 rounded-lg p-4 mb-6">
      <h3 className="font-semibold text-cine-secondary mb-4">Filtrar</h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label htmlFor="filter-genre" className="block text-sm text-cine-secondary/70 mb-1">
            Género
          </label>
          <select
            id="filter-genre"
            value={genre}
            onChange={handleGenreChange}
            className="w-full bg-cine-secondary border border-cine-secondary/20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          >
            <option value="">Todos</option>
            <option value="Drama">Drama</option>
            <option value="Comedia">Comedia</option>
            <option value="Acción">Acción</option>
            <option value="Sci-Fi">Sci-Fi</option>
            <option value="Terror">Terror</option>
          </select>
        </div>
        <div>
          <label htmlFor="filter-year" className="block text-sm text-cine-secondary/70 mb-1">
            Año
          </label>
          <input
            id="filter-year"
            type="number"
            value={year}
            onChange={handleYearChange}
            placeholder="Ej. 2023"
            className="w-full bg-cine-secondary border border-cine-secondary/20 text-cine-secondary rounded px-3 py-2 focus:outline-none focus:border-cine-accent"
          />
        </div>
        <div className="flex items-center gap-2">
          <input
            id="filter-optimized"
            type="checkbox"
            checked={optimizedOnly}
            onChange={handleOptimizedChange}
            className="rounded border-cine-secondary/30 text-cine-accent focus:ring-cine-accent"
          />
          <label htmlFor="filter-optimized" className="text-sm text-cine-secondary/70 cursor-pointer">
            Solo optimizado
          </label>
        </div>
      </div>
      <div className="mt-4 flex gap-2">
        <button
          onClick={() => {
            setGenre('')
            setYear('')
            setOptimizedOnly(false)
            onFilterChange({})
          }}
          className="text-xs text-cine-secondary/70 hover:text-cine-accent underline"
        >
          Limpiar filtros
        </button>
      </div>
    </div>
  )
}
