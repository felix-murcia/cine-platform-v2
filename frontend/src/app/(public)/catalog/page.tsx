"use client"

import { Suspense } from "react"
import UserDropdown from "@/components/UserDropdown"
import { CatalogSearch } from "@/components/CatalogSearch"
import { MovieGrid } from "@/components/MovieGrid"
import { MovieGridSkeleton } from "@/components/MovieGridSkeleton"

export default function CatalogPage() {
  return (
    <div className="space-y-8">
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Películas</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <CatalogSearch kind="movies" />
          <UserDropdown />
        </div>
      </div>

      <Suspense fallback={<MovieGridSkeleton />}>
        <MovieGrid endpoint="/catalog/movies" />
      </Suspense>
    </div>
  )
}