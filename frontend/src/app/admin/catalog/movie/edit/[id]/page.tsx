"use client";

export const dynamic = 'force-dynamic'
import { useEffect, useState } from "react";
import AdminLayout from "@/components/AdminLayout";
import { AdminGuard } from "@/components/AdminGuard";
import { MovieForm, type MovieFormData, type MovieInfrastructure } from "@/components/MovieForm";
import { ArrowLeft } from "lucide-react";
import { apiClient } from "@/lib/api";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Loader2 } from "lucide-react";

interface MovieDetail {
  title?: string | null;
  year?: number | null;
  poster?: string | null;
  plot?: string | null;
  genre?: string | null;
  director?: string | null;
  imdb_id?: string | null;
  actors?: string | null;
  imdb_rating?: number | null;
  runtime?: number | null;
  language?: string | null;
  country?: string | null;
  awards?: string | null;
  box_office?: string | null;
  production?: string | null;
  thumbnail?: string | null;
  duration?: number | null;
  size?: number | null;
  metadata_source?: string | null;
  path?: string | null;
  filename?: string | null;
  codec?: string | null;
  resolution?: string | null;
  is_optimized?: boolean | null;
  optimized_profile?: string | null;
}

function toText(value: string | number | null | undefined): string {
  return value === null || value === undefined ? "" : String(value);
}

function toFormData(movie: MovieDetail): MovieFormData {
  return {
    title: toText(movie.title),
    year: toText(movie.year),
    poster: toText(movie.poster),
    plot: toText(movie.plot),
    genre: toText(movie.genre),
    director: toText(movie.director),
    imdb_id: toText(movie.imdb_id),
    actors: toText(movie.actors),
    imdb_rating: toText(movie.imdb_rating),
    runtime: toText(movie.runtime),
    language: toText(movie.language),
    country: toText(movie.country),
    awards: toText(movie.awards),
    box_office: toText(movie.box_office),
    production: toText(movie.production),
    thumbnail: toText(movie.thumbnail),
    duration: toText(movie.duration),
    size: toText(movie.size),
    metadata_source: toText(movie.metadata_source),
  };
}

function toInfrastructure(movie: MovieDetail): MovieInfrastructure {
  return {
    path: movie.path ?? "",
    filename: movie.filename ?? "",
    codec: movie.codec ?? "",
    resolution: movie.resolution ?? "",
    is_optimized: Boolean(movie.is_optimized),
    optimized_profile: movie.optimized_profile ?? "",
  };
}

function EditMovieContent() {
  const params = useParams();
  const movieId = params.id as string;

  const [movieData, setMovieData] = useState<MovieFormData | null>(null);
  const [infrastructure, setInfrastructure] = useState<MovieInfrastructure | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMovie = async () => {
      try {
        const data = await apiClient.get<MovieDetail>(`/catalog/movies/${movieId}`);
        setMovieData(toFormData(data));
        setInfrastructure(toInfrastructure(data));
      } catch (err: any) {
        setError(err?.response?.data?.detail || "Error al cargar la película");
      } finally {
        setLoading(false);
      }
    };
    fetchMovie();
  }, [movieId]);

  if (loading) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[400px]">
          <Loader2 className="w-8 h-8 animate-spin text-amber-400" />
        </div>
      </AdminLayout>
    );
  }

  if (error) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[400px] text-red-500">
          {error}
        </div>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <div className="space-y-6 max-w-3xl mx-auto">
        <div className="flex items-center gap-4">
          <Link
            href="/admin/catalog"
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 transition-colors"
            title="Volver"
          >
            <ArrowLeft size={20} />
          </Link>
          <div>
            <span className="page-label">Administración / Catálogo</span>
            <h1 className="page-heading">Editar Película</h1>
          </div>
        </div>

        <div className="bg-slate-900 border border-white-7 rounded-xl p-6">
          <MovieForm
            initialData={movieData ?? undefined}
            infrastructure={infrastructure ?? undefined}
          />
        </div>
      </div>
    </AdminLayout>
  );
}

export default function EditMoviePage() {
  return (
    <AdminGuard>
      <EditMovieContent />
    </AdminGuard>
  );
}
