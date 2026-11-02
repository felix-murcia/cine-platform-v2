"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import Link from "next/link";
import UserDropdown from "@/components/UserDropdown";

export const dynamic = 'force-dynamic'

interface MovieItem {
  id: string;
  title: string;
  genre: string;
  year: number | null;
  poster?: string | null;
  language?: string | null;
  is_new?: boolean;
  new_label?: string;
}

interface MoviesByGenre {
  [genre: string]: MovieItem[];
}

function useMoviesByGenre() {
  return useQuery({
    queryKey: ["movies-by-genre"],
    queryFn: async () => {
      const data = await apiClient.get<MoviesByGenre>(`/catalog/movies/by-genre`);
      return data;
    },
  });
}

/** Orden de categorías mostrado (más populares primero, como el legacy). */
const CATEGORY_ORDER = [
  "terror", "sci_fi", "suspense", "drama", "comedia",
  "action", "thriller", "western", "crimen",
];

/** Formatea el nombre de la categoría para mostrar (igual que legacy). */
function formatCategoryName(genre: string): string {
  if (genre === "Sin categoría") return "Sin categoría";
  return genre
    .split("_")
    .map((word) => {
      if (word.length === 0) return word;
      return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
    })
    .join(" ");
}

/** Ordena los géneros: primero los de CATEGORY_ORDER, luego el resto alfabético. */
function sortedGenres(genres: string[]): string[] {
  const set = new Set(genres);
  const ordered = CATEGORY_ORDER.filter((g) => set.has(g));
  const rest = genres
    .filter((g) => !CATEGORY_ORDER.includes(g))
    .sort();
  return [...ordered, ...rest];
}

function GenreCarousel({ genre, movies }: { genre: string; movies: MovieItem[] }) {
  const label = formatCategoryName(genre);

  return (
    <section className="category-section">
      <div className="category-header flex items-center justify-between mb-3">
        <h3 className="font-playfair font-black text-xl text-amber-400">{label}</h3>
        <span className="text-xs text-slate-500 uppercase tracking-wider">
          {movies.length} película{movies.length !== 1 ? "s" : ""}
        </span>
      </div>
      <div className="carousel-container relative">
        <button
          className="carousel-btn prev absolute left-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all disabled:opacity-50 disabled:pointer-events-none"
          onClick={() => {
            const el = document.getElementById(`track-${genre}`);
            el?.scrollBy({ left: -400, behavior: "smooth" });
          }}
        >
          <span>&lsaquo;</span>
        </button>
        <div
          id={`track-${genre}`}
          className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide"
        >
          {movies.map((movie) => (
            <div key={movie.id} className="carousel-item flex-shrink-0 min-w-[200px]">
              <Link href={`/movies/${movie.id}`} className="card-gradient-wrapper block">
                <div className={`media-card ${movie.is_new ? "new-movie" : ""}`}>
                  {movie.poster ? (
                    <img className="movie-thumb" alt={movie.title} loading="lazy" src={movie.poster} data-movie-title={movie.title} data-movie-year={movie.year} />
                  ) : (
                    <img className="movie-thumb" alt={movie.title} loading="lazy" src="/images/default.avif" data-movie-title={movie.title} data-movie-year={movie.year} />
                  )}
                  <div className="movie-title">{movie.title}</div>
                  {movie.is_new && movie.new_label && (
                    <span className={`new-badge ${movie.new_label.toLowerCase()}`}>{movie.new_label}</span>
                  )}
                  {movie.language && (
                    <span className={`lang-badge lang-${movie.language}`}>{movie.language.toUpperCase()}</span>
                  )}
                </div>
              </Link>
            </div>
          ))}
        </div>
        <button
          className="carousel-btn next absolute right-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all disabled:opacity-50 disabled:pointer-events-none"
          onClick={() => {
            const el = document.getElementById(`track-${genre}`);
            el?.scrollBy({ left: 400, behavior: "smooth" });
          }}
        >
          <span>&rsaquo;</span>
        </button>
      </div>
    </section>
  );
}

export default function CatalogPage() {
  const { data, isLoading, error } = useMoviesByGenre();

  if (isLoading) {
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
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-slate-400">Cargando catálogo...</p>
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
            <h1 className="page-heading">Películas</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <UserDropdown />
          </div>
        </div>
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-red-500">Error cargando el catálogo</p>
        </div>
      </div>
    );
  }

  const genres = data ? sortedGenres(Object.keys(data)) : [];

  if (!data || genres.length === 0) {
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
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-slate-400">No hay películas disponibles</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Películas</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <UserDropdown />
        </div>
      </div>

      {/* Carruseles de categorías */}
      <div className="grid grid-cols-1 gap-8">
        {genres.map((genre) => (
          <GenreCarousel key={genre} genre={genre} movies={data[genre] ?? []} />
        ))}
      </div>
    </div>
  );
}
