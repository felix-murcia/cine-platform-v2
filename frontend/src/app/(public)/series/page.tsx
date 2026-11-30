"use client"

import { Suspense } from "react"
import UserDropdown from "@/components/UserDropdown"
import { CatalogSearch } from "@/components/CatalogSearch"
import { SeriesGrid } from "@/components/SeriesGrid"
import { SeriesGridSkeleton } from "@/components/SeriesGridSkeleton"

export default function SeriesPage() {
  return (
    <div className="space-y-8">
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Series</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <CatalogSearch kind="series" />
          <UserDropdown />
        </div>
      </div>

      <Suspense fallback={<SeriesGridSkeleton />}>
        <SeriesGrid endpoint="/catalog/series" />
      </Suspense>
    </div>
  )
}