"use client"

import { useState, useEffect, useCallback } from 'react'

interface SearchBarProps {
  onResults?: (query: string) => void
  debounceMs?: number
}

export function SearchBar({ onResults, debounceMs = 400 }: SearchBarProps = {}) {
  const [query, setQuery] = useState('')

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setQuery(e.target.value)
    },
    []
  )

  useEffect(() => {
    const timer = setTimeout(() => {
      if (query.trim()) {
        onResults?.(query)
      }
    }, debounceMs)

    return () => clearTimeout(timer)
  }, [query, debounceMs, onResults])

  return (
    <div className="relative w-full max-w-xl">
      <input
        type="search"
        placeholder="Buscar películas..."
        value={query}
        onChange={handleChange}
        className="w-full bg-cine-secondary/5 border border-cine-secondary/20 text-cine-secondary rounded-lg px-4 py-3 focus:outline-none focus:border-cine-accent focus:ring-1 focus:ring-cine-accent transition placeholder-cine-secondary/50"
      />
    </div>
  )
}
