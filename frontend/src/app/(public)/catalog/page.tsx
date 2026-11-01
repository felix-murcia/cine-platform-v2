"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import Link from "next/link";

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
          <div className="relative group">
            <button className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white-7 bg-[#111111] hover:bg-[#141414] hover:border-amber-500/50 transition-all">
              <img src="/static/images/default.avif" alt="Perfil" className="w-8 h-8 rounded-full object-cover border border-white-7" />
              <span className="hidden sm:block text-sm font-medium text-white">Administrador del Sistema</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-slate-400">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </button>
            <div className="absolute right-0 mt-2 w-56 bg-[#111111] border border-white-7 rounded-lg shadow-xl shadow-black-60 hidden group-hover:block z-50">
              <div className="px-4 py-3 border-b border-white-7">
                <div className="flex flex-col gap-1">
                  <strong className="text-white text-sm">Administrador del Sistema</strong>
                  <span className="text-slate-500 text-xs">admin@cine.local</span>
                </div>
              </div>
              <div className="border-y border-white-7">
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" /></svg>
                  Mi Perfil
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><circle cx="12" cy="12" r="3" /><path d="M19.07 4.93a10 10 0 0 1 0 14.14M4.93 4.93a10 10 0 0 0 0 14.14" /></svg>
                  Configuración
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></svg>
                  Mi Watchlist
                </button>
                <button className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M12 5v14M5 12h14" /></svg>
                  Proponer película / serie
                </button>
                <div className="border-t border-white-7"></div>
                <a href="/logout" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><polyline points="16 17 21 12 16 7" /><line x1="21" y1="12" x2="9" y2="12" /></svg>
                  Cerrar Sesión
                </a>
              </div>
            </div>
          </div>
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
