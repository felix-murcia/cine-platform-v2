"use client"

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { SerieCard } from '@/components/SerieCard'
import UserDropdown from '@/components/UserDropdown'
import { useFavoriteIds } from '@/hooks/useFavoriteIds'

interface SerieItem {
  id: string
  name: string
  poster?: string | null
  year_start?: number | null
  genre?: string | null
  created_at?: string | null
}

interface SeriesByGenre {
  [genre: string]: SerieItem[]
}

function useSeriesByGenre() {
  return useQuery({
    queryKey: ["series-by-genre"],
    queryFn: async () => {
      const data = await apiClient.get<SeriesByGenre>(`/catalog/series/by-genre`);
      return data;
    },
  });
}

/** Orden de categorías mostrado (más populares primero). */
const CATEGORY_ORDER = [
  "terror", "sci_fi", "suspense", "drama", "comedia",
  "action", "thriller", "western", "crimen",
];

function formatCategoryName(genre: string | null): string {
  if (!genre || genre === "Sin categoría") return "Sin categoría";
  return genre
    .split("_")
    .map((word) => {
      if (word.length === 0) return word;
      return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
    })
    .join(" ");
}

function sortedGenres(genres: string[]): string[] {
  const set = new Set(genres);
  const ordered = CATEGORY_ORDER.filter((g) => set.has(g));
  const rest = genres.filter((g) => !CATEGORY_ORDER.includes(g)).sort();
  return [...ordered, ...rest];
}

/** Construye la URL del póster: data URL, URL local, URL remota HTTPS o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return "/images/default.avif";
  if (poster.startsWith("data:") || poster.startsWith("/") || poster.startsWith("https://")) return poster;
  return "/images/default.avif";
}

function GenreCarousel({
  genre,
  series,
  favoriteIds,
}: {
  genre: string | null
  series: SerieItem[]
  favoriteIds: ReadonlySet<string>
}) {
  const label = formatCategoryName(genre);
  const trackId = `track-${String(genre).replace(/\s+/g, "-")}`;

  return (
    <section className="category-section">
      <div className="category-header flex items-center justify-between mb-3">
        <div className="flex flex-col gap-1">
          <h3 className="category-title font-playfair font-black text-xl text-amber-400">
            {label}
          </h3>
          <span className="text-xs text-slate-500 uppercase tracking-wider">
            {series.length} serie{series.length !== 1 ? "s" : ""}
          </span>
        </div>
      </div>
      <div className="carousel-container relative">
        <button
          className="carousel-btn prev absolute left-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all disabled:opacity-50 disabled:pointer-events-none"
          onClick={() => {
            const el = document.getElementById(trackId);
            el?.scrollBy({ left: -400, behavior: "smooth" });
          }}
        >
          <span>&lsaquo;</span>
        </button>
        <div
          id={trackId}
          className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide"
        >
          {series.map((serie) => (
            <SerieCard
              key={serie.id}
              id={serie.id}
              name={serie.name}
              poster={posterSrc(serie.poster)}
              year_start={serie.year_start}
              genre={serie.genre}
              created_at={serie.created_at}
              favorite={favoriteIds.has(serie.id)}
            />
          ))}
        </div>
        <button
          className="carousel-btn next absolute right-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all disabled:opacity-50 disabled:pointer-events-none"
          onClick={() => {
            const el = document.getElementById(trackId);
            el?.scrollBy({ left: 400, behavior: "smooth" });
          }}
        >
          <span>&rsaquo;</span>
        </button>
      </div>
    </section>
  );
}

export default function SeriesPage() {
  const { data: genreData, isLoading: genreLoading, error: genreError } = useSeriesByGenre();
  const { favoriteIds } = useFavoriteIds('serie');

  const isLoading = genreLoading;
  const error = genreError;

  if (isLoading) {
    return (
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Catálogo</span>
            <h1 className="page-heading">Series</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <UserDropdown />
          </div>
        </div>
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-slate-400">Cargando series...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Catálogo</span>
            <h1 className="page-heading">Series</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <UserDropdown />
          </div>
        </div>
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-red-500">Error cargando series</p>
        </div>
      </div>
    );
  }

  const genres = genreData ? sortedGenres(Object.keys(genreData)) : [];

  if (genres.length === 0) {
    return (
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Catálogo</span>
            <h1 className="page-heading">Series</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <UserDropdown />
          </div>
        </div>
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-slate-400">No hay series disponibles</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Series</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <UserDropdown />
        </div>
      </div>

      {/* ── CARRUSELES POR CATEGORÍA ── */}
      <div className="grid grid-cols-1 gap-8">
        {genres.map((genre) => (
          <GenreCarousel
            key={genre}
            genre={genre}
            series={genreData?.[genre] ?? []}
            favoriteIds={favoriteIds}
          />
        ))}
      </div>
    </div>
  );
}
