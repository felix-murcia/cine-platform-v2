"use client";

import { useSuspenseQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { MovieCard } from "@/components/MovieCard";

interface MovieItem {
  id: string;
  imdb_id?: string | null;
  title: string;
  genre: string | null;
  year: number | null;
  poster?: string | null;
  has_poster?: boolean;
  language?: string | null;
  created_at?: string | null;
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

export function RecentCarousel() {
  const { data: movies = [] } = useSuspenseQuery({
    queryKey: ["movies-recent", 24],
    queryFn: async () => {
      return await apiClient.get<MovieItem[]>("/catalog/movies/recent?limit=24");
    },
  });

  return (
    <section className="category-section" style={{ minHeight: "450px" }}>
      <div className="category-header flex items-center justify-between mb-3">
        <div className="flex flex-col gap-1">
          <h3 className="category-title font-playfair font-black text-xl text-amber-400">
            Novedades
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
            const el = document.getElementById("track-novedades");
            el?.scrollBy({ left: -400, behavior: "smooth" });
          }}
        >
          <span>&lsaquo;</span>
        </button>
        <div
          id="track-novedades"
          className="carousel-track flex gap-4 overflow-x-auto pb-4 scrollbar-hide"
          style={{ alignItems: "flex-start" }}
        >
          {movies.map((movie) => (
            <div key={movie.id} className="carousel-item" style={{ width: "200px", flexShrink: 0 }}>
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
            const el = document.getElementById("track-novedades");
            el?.scrollBy({ left: 400, behavior: "smooth" });
          }}
        >
          <span>&rsaquo;</span>
        </button>
      </div>
    </section>
  );
}

export function GenreCarousel({ genre }: { genre: string | null }) {
  const label = formatCategoryName(genre);
  const trackId = "track-" + String(genre).replace(/\s+/g, "-");

  const { data: genreData } = useSuspenseQuery({
    queryKey: ["movies-by-genre"],
    queryFn: async () => {
      return await apiClient.get<Record<string, MovieItem[]>>("/catalog/movies/by-genre");
    },
  });

  const movies = genre ? genreData?.[genre] ?? [] : [];

  if (movies.length === 0) return null;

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
          style={{ alignItems: "flex-start" }}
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

export function GenreCarousels() {
  const { data: genreData } = useSuspenseQuery({
    queryKey: ["movies-by-genre"],
    queryFn: async () => {
      return await apiClient.get<Record<string, MovieItem[]>>("/catalog/movies/by-genre");
    },
  });

  const genres = genreData ? sortedGenres(Object.keys(genreData)) : [];

  return (
    <div className="grid grid-cols-1 gap-8">
      {genres.map((genre) => (
        <GenreCarousel key={genre} genre={genre} />
      ))}
    </div>
  );
}