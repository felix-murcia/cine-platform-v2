import { Suspense } from "react";
import UserDropdown from "@/components/UserDropdown";
import { RecentCarousel, GenreCarousels } from "./CatalogCarousels";

export default function CatalogPage() {
  return (
    <div className="space-y-8">
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Películas</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <UserDropdown />
        </div>
      </div>

      <Suspense fallback={<CarouselSkeleton />}>
        <RecentCarousel />
      </Suspense>

      <Suspense fallback={<CarouselSkeleton />}>
        <GenreCarousels />
      </Suspense>
    </div>
  );
}

function CarouselSkeleton() {
  return (
    <section className="category-section" style={{ minHeight: "450px" }}>
      <div className="category-header flex items-center justify-between mb-3">
        <div className="flex flex-col gap-1">
          <h3 className="category-title font-playfair font-black text-xl text-amber-400 animate-pulse">
            Cargando...
          </h3>
        </div>
      </div>
      <div className="carousel-container relative">
        <div className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide" style={{ alignItems: "flex-start" }}>
          {[...Array(6)].map((_, i) => (
            <div key={i} className="carousel-item" style={{ width: "200px", flexShrink: 0 }}>
              <div className="card-gradient-wrapper">
                <div className="media-card new-movie animate-pulse">
                  <div className="aspect-[2/3] bg-slate-800 rounded-lg" />
                  <div className="mt-2 h-4 bg-slate-700 rounded w-3/4 animate-pulse" />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}