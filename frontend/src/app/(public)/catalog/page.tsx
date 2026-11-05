 "use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import UserDropdown from "@/components/UserDropdown";
import { MovieCard } from "@/components/MovieCard";
import { useEffect, useState } from "react";

interface MovieItem {
  id: string;
  imdb_id?: string | null;
  title: string;
  genre: string | null;
  year: number | null;
  poster?: string | null;
  has_poster?: boolean;
  language?: string | null;
  is_new?: boolean;
  new_label?: string;
  created_at?: string | null;
}

interface MoviesByGenre {
  [genre: string]: MovieItem[];
}

function useMoviesByGenre() {
  return useQuery({
    queryKey: ["movies-by-genre"],
    queryFn: async () => {
      return await apiClient.get<MoviesByGenre>("/catalog/movies/by-genre");
    },
  });
}

function useRecentMovies(limit = 24) {
  return useQuery({
    queryKey: ["movies-recent", limit],
    queryFn: async () => {
      return await apiClient.get<MovieItem[]>(
        "/catalog/movies/recent?limit=" + limit
      );
    },
  });
}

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

function GenreCarousel({ genre, movies }: { genre: string | null; movies: MovieItem[] }) {
  const label = formatCategoryName(genre);
  const trackId = "track-" + String(genre).replace(/\s+/g, "-");

  return (
    <section className="category-section" style={{ minHeight: "450px" }}>
      <div className="category-header flex items-center justify-between mb-3">
        <div className="flex flex-col gap-1">
          <h3 className="category-title font-playfair font-black text-xl text-amber-400">
            {label}
          </h3>
          <span className="text-xs text-slate-500 uppercase tracking-wider">
            {movies.length} película{movies.length !== 1 ? "s" : ""}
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
          style={{ height: "356px", minHeight: "356px", alignItems: "flex-start" }}
        >
          {movies.map((movie) => (
            <div
              key={movie.id}
              className="carousel-item"
              style={{ width: "200px", flexShrink: 0 }}
            >
              <MovieCard
                id={movie.id}
                imdb_id={movie.imdb_id}
                title={movie.title}
                poster={movie.poster}
                has_poster={movie.has_poster}
                year={movie.year}
                genre={movie.genre}
                created_at={movie.created_at}
                language={movie.language}
              />
            </div>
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

export default function CatalogPage() {
  const { data: recentData, isLoading: recentLoading, error: recentError } = useRecentMovies(24);
  const { data: genreData, isLoading: genreLoading, error: genreError } = useMoviesByGenre();

  const isLoading = recentLoading || genreLoading;
  const error = recentError || genreError;

  // Debug: log loading state
  useEffect(() => {
    console.log('[CatalogPage] isLoading:', isLoading, 'recentLoading:', recentLoading, 'genreLoading:', genreLoading);
  }, [isLoading, recentLoading, genreLoading]);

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

  const recent = recentData ?? [];
  const genres = genreData ? sortedGenres(Object.keys(genreData)) : [];

  if (!recent.length && genres.length === 0) {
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
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Catálogo</span>
          <h1 className="page-heading">Películas</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4">
          <UserDropdown />
        </div>
      </div>

      {recent.length > 0 && (
        <GenreCarousel genre="Novedades" movies={recent} />
      )}

      <div className="grid grid-cols-1 gap-8">
        {genres.map((genre) => (
          <GenreCarousel key={genre} genre={genre} movies={genreData?.[genre] ?? []} />
        ))}
      </div>
    </div>
  );
}