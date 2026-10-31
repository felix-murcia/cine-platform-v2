"use client";

import { useEffect, useState } from "react";
import AdminLayout from "@/components/AdminLayout";
import { AdminGuard } from "@/components/AdminGuard";
import { MovieForm } from "@/components/MovieForm";
import { ArrowLeft } from "lucide-react";
import { apiClient } from "@/lib/api";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";

interface MovieDetail {
  title: string;
  year: number | null;
  poster: string | null;
  plot: string | null;
  genre: string | null;
  director: string | null;
}

function EditMovieContent() {
  const params = useParams();
  const router = useRouter();
  const movieId = params.id as string;

  const [movieData, setMovieData] = useState<{
    title: string;
    year: string;
    poster: string;
    plot: string;
    genre: string;
    director: string;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchMovie = async () => {
      try {
        const data = await apiClient.get<MovieDetail>(`/catalog/movies/${movieId}`);
        setMovieData({
          title: data.title || "",
          year: data.year?.toString() || "",
          poster: data.poster || "",
          plot: data.plot || "",
          genre: data.genre || "",
          director: data.director || "",
        });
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
          <MovieForm initialData={movieData ?? undefined} />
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