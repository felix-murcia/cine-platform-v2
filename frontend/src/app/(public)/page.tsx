"use client";

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';
import type { Movie } from '@/types/domain';

export default function HomePage() {
  const { data: moviesPage, isLoading, error } = useQuery({
    queryKey: ['movies', 'home'],
    queryFn: async () => {
      const response = await apiClient.get<{
        items: Movie[];
        total: number;
        limit: number;
        offset: number;
      }>('/catalog/movies?limit=12');
      return response;
    },
    staleTime: 5 * 60 * 1000,
  });

  if (isLoading) {
    return (
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Catálogo</span>
            <h1 className="page-heading">Películas</h1>
          </div>
        </div>
        <div className="grid grid-cols-1 gap-8">
          <div className="category-section">
            <div className="category-header mb-4">
              <h3 className="font-playfair font-black text-xl text-amber-400">Novedades</h3>
            </div>
            <div className="carousel-container relative">
              <div className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="carousel-item flex-shrink-0 min-w-[200px]">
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
          </div>
        </div>
      </div>
    );
  }

  if (error || !moviesPage?.items?.length) {
    return (
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Catálogo</span>
            <h1 className="page-heading">Películas</h1>
          </div>
        </div>
        <div className="text-center py-16 text-slate-500">
          <p className="text-lg">No hay películas disponibles</p>
        </div>
      </div>
    );
  }

  const movies = moviesPage.items;

  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Películas</h1>
        </div>
      </div>

      {/* Carruseles de categorías */}
      <div className="grid grid-cols-1 gap-8">
        <div className="category-section">
          <div className="category-header mb-4">
            <h3 className="font-playfair font-black text-xl text-amber-400">Novedades</h3>
          </div>
          <div className="carousel-container relative">
            <button className="carousel-btn prev absolute left-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
              <span>&lsaquo;</span>
            </button>
            <div className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide" id="carousel-Novedades">
              {movies.map((movie) => (
                <div key={movie.id} className="carousel-item flex-shrink-0 min-w-[200px]">
                  <div className="card-gradient-wrapper">
                    <div className="media-card new-movie">
                      <img
                        className="movie-thumb loaded"
                        alt={movie.title}
                        loading="lazy"
                        src={movie.thumbnail || '/images/default.avif'}
                        data-movie-title={movie.title}
                        data-movie-year={movie.year?.toString() || 'N/A'}
                      />
                      <div className="movie-title">{movie.title}</div>
                      {movie.year && <span className="lang-badge lang-en">{movie.year}</span>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <button className="carousel-btn next absolute right-0 top-1/2 -translate-y-1/2 z-10 p-2 bg-[#111111] border border-white-7 hover:bg-[#141414] hover:border-amber-400 rounded-full transition-all">
              <span>&rsaquo;</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
