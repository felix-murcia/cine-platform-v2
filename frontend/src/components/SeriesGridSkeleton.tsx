"use client"

/**
 * Skeleton loader for SeriesGrid - matches grid layout exactly.
 */
export function SeriesGridSkeleton() {
  return (
    <div className="movie-grid-container">
      <div className="sort-toolbar animate-pulse" style={{ height: '60px', borderRadius: '8px', background: '#0a0a0a' }} />
      <div className="movie-grid grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 gap-4 mt-4">
        {[...Array(20)].map((_, i) => (
          <div key={i} className="animate-pulse">
            <div className="aspect-[2/3] bg-slate-800 rounded-lg" />
            <div className="mt-2 h-4 bg-slate-700 rounded w-3/4" />
            <div className="mt-1 h-3 bg-slate-700 rounded w-1/2" />
          </div>
        ))}
      </div>
      <nav className="pagination animate-pulse" style={{ height: '48px', marginTop: '32px', borderRadius: '8px', background: '#0a0a0a' }} />
    </div>
  )
}