"use client"

import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { apiClient } from '@/lib/api'
import { SearchBar } from '@/components/SearchBar'
import { SearchResults } from '@/components/SearchResults'

interface MovieItem {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

interface MoviePage {
  items: MovieItem[]
  total: number
  limit: number
  offset: number
}

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<MovieItem[]>([])

  const searchResults = useQuery({
    queryKey: ['search', query],
    queryFn: async () => {
      const data = await apiClient.get<MoviePage>(
        `/catalog/movies/search?q=${encodeURIComponent(query)}&limit=20&offset=0`
      )
      return data.items
    },
    enabled: !!query.trim(),
  })

  const handleSearch = (q: string) => {
    setQuery(q)
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Búsqueda</h1>
      <SearchBar onResults={handleSearch} />
      {query.trim() && (
        <div className="mt-8">
          <SearchResults
            results={searchResults.data ?? []}
            query={query}
          />
        </div>
      )}
    </div>
  )
}
