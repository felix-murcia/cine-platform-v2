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
  year: number;
  poster?: string | null;
  language?: string;
  is_new?: boolean;
  new_label?: string;
}

interface MoviePage {
  items: MovieItem[];
  total: number;
  limit: number;
  offset: number;
}

function useMovies(limit = 24, offset = 0) {
  return useQuery({
    queryKey: ["movies", limit, offset],
    queryFn: async () => {
      const data = await apiClient.get<MoviePage>(`/catalog/movies?limit=${limit}&offset=${offset}`);
      return data;
    },
  });
}

export default function CatalogPage() {
  const { data, isLoading, error } = useMovies(24, 0);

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
        <div className="category-section">
          <div className="category-header mb-4">
            <h3 className="font-playfair font-black text-xl text-amber-400">Novedades</h3>
          </div>
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-20">
              <p className="text-slate-400">Cargando películas...</p>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center justify-center py-20">
              <p className="text-red-500">Error cargando películas</p>
            </div>
          ) : !data || data.items.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20">
              <p className="text-slate-400">No hay películas disponibles</p>
            </div>
          ) : (
            <div className="carousel-container relative">
              <button className="carousel-btn prev absolute left-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
                <span>&lsaquo;</span>
              </button>
              <div className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide">
                {data.items.map((movie) => (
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
              <button className="carousel-btn next absolute right-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
                <span>&rsaquo;</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
