"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import Link from "next/link";
import UserDropdown from "@/components/UserDropdown";

export const dynamic = 'force-dynamic'

interface MovieItem {
  id: string;
  imdb_id?: string | null;
  title: string;
  genre: string | null;
  year: number | null;
  poster?: string | null;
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
      const data = await apiClient.get<MoviesByGenre>(`/catalog/movies/by-genre`);
      return data;
    },
  });
}

function useRecentMovies(limit = 24) {
  return useQuery({
    queryKey: ["movies-recent", limit],
    queryFn: async () => {
      const data = await apiClient.get<MovieItem[]>(`/catalog/movies/recent?limit=${limit}`);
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

/** Calcula los días transcurridos desde una fecha ISO (como el legacy). */
function daysAgo(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const ms = Date.now() - new Date(iso).getTime();
  return Math.floor(ms / (1000 * 60 * 60 * 24));
}

/** Badge de novedad idéntico al legacy: HOY / AYER / HACE X DÍAS / reciente. */
function NewBadge({ createdAt }: { createdAt?: string | null }) {
  const da = daysAgo(createdAt);
  if (da === null) return null;

  if (da === 0) {
    return (
      <span className="new-badge hoy" aria-label="Añadida hoy">HOY</span>
    );
  }
  if (da === 1) {
    return (
      <span className="new-badge ayer" aria-label="Añadida ayer">AYER</span>
    );
  }
  if (da <= 7) {
    return (
      <span className="new-badge semana" aria-label={`Añadida hace ${da} días`}>
        HACE {da} DÍAS
      </span>
    );
  }
  return (
    <span className="new-badge reciente" aria-label="Añadida recientemente">
      &nbsp;
    </span>
  );
}

/** Idioma badge (igual que legacy). */
function LangBadge({ language }: { language?: string | null }) {
  if (!language) return null;
  const code = language.toLowerCase();
  let klass = "lang-badge lang-other";
  if (code === "es" || code.includes("spa")) klass = "lang-badge lang-es";
  else if (code === "en" || code.includes("eng")) klass = "lang-badge lang-en";
  return <span className={klass}>{code.toUpperCase()}</span>;
}

/** Construye la URL del póster: data URL (AVIF embebido en BD) o default.avif. */
function posterSrc(poster?: string | null): string {
  if (!poster) return "/images/default.avif";
  if (poster.startsWith("data:") || poster.startsWith("/")) return poster;
  return "/images/default.avif";
}

function MovieCard({ movie }: { movie: MovieItem }) {
  return (
    <div className="carousel-item">
      <Link href={`/movies/${movie.id}`} className="card-gradient-wrapper block">
        <div className="media-card">
          <img
            className="movie-thumb"
            alt={movie.title}
            loading="lazy"
            src={posterSrc(movie.poster)}
            data-movie-title={movie.title}
            data-movie-year={movie.year}
          />
          <NewBadge createdAt={movie.created_at} />
          <LangBadge language={movie.language} />
          <div className="movie-title">{movie.title}</div>
        </div>
      </Link>
    </div>
  );
}

function GenreCarousel({ genre, movies }: { genre: string | null; movies: MovieItem[] }) {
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
        >
          {movies.map((movie) => (
            <MovieCard key={movie.id} movie={movie} />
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

      {/* ── SECCIÓN NOVEDADES ── */}
      {recent.length > 0 && (
        <GenreCarousel genre="Novedades" movies={recent} />
      )}

      {/* ── CARRUSELES POR CATEGORÍA ── */}
      <div className="grid grid-cols-1 gap-8">
        {genres.map((genre) => (
          <GenreCarousel key={genre} genre={genre} movies={genreData?.[genre] ?? []} />
        ))}
      </div>
    </div>
  );
}
