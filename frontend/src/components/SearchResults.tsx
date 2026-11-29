import Link from 'next/link'

interface SearchResultItem {
  id: string
  title: string
  poster?: string | null
  year?: number | null
  genre?: string | null
}

interface SearchResultsProps {
  results: SearchResultItem[]
  query: string
  onSelect?: (mediaId: string) => void
}

export function SearchResults({
  results,
  query,
  onSelect,
}: SearchResultsProps) {
  if (!query.trim()) {
    return null
  }

  if (results.length === 0) {
    return (
      <div className="p-4 text-center text-cine-secondary-70">
        No se encontraron resultados para &quot;{query}&quot;
      </div>
    )
  }

  return (
    <div className="bg-cine-secondary-10 border border-cine-secondary-20 rounded-lg">
      <div className="px-4 py-2 border-b border-cine-secondary-20">
        <h3 className="font-medium text-cine-secondary">Resultados para &quot;{query}&quot;</h3>
      </div>
      <div className="divide-y divide-cine-secondary-10">
        {results.map((result) => (
          <Link
            key={result.id}
            href={`/movies/${result.id}`}
            onClick={() => onSelect?.(result.id)}
            className="block px-4 py-3 hover:bg-cine-secondary-5 transition"
          >
            <div className="flex items-center gap-3">
              {result.poster ? (
                <img
                  src={result.poster}
                  alt={result.title}
                  loading="lazy"
                  className="w-12 h-16 object-cover rounded"
                />
              ) : (
                <div className="w-12 h-16 bg-cine-secondary-20 rounded flex items-center justify-center">
                  <span className="text-[10px] text-cine-secondary-50">{result.title.slice(0, 2)}</span>
                </div>
              )}
              <div>
                <h4 className="font-medium text-cine-secondary">{result.title}</h4>
                <p className="text-xs text-cine-secondary-60">
                  {result.year || ''} {result.genre ? '· ' + result.genre : ''}
                </p>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
