"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { Film } from "lucide-react";
import { Loader2, Edit, Trash2, ChevronLeft, ChevronRight } from "lucide-react";

interface MovieItem {
  id: string;
  title: string;
  year?: number | null;
  genre?: string | null;
  is_optimized?: boolean;
  poster?: string | null;
}

interface PageResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

interface AdminMovieListProps {
  limit: number;
  offset: number;
  query?: string;
  onEdit: (id: string) => void;
  onDelete: (id: string, title: string) => Promise<void>;
  deletePending?: string | null;
}

export function AdminMovieList({
  limit,
  offset,
  query,
  onEdit,
  onDelete,
  deletePending = null,
}: AdminMovieListProps) {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["admin-movies", limit, offset, query],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
      if (query) params.set("q", query);
      const data = await apiClient.get<PageResponse<MovieItem>>(`/catalog/movies?${params.toString()}`);
      return data;
    },
    retry: 0,
  });

  const totalPages = Math.ceil((data?.total || 0) / limit);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-16">
        <Loader2 className="w-8 h-8 animate-spin text-amber-400" />
        <span className="ml-3 text-slate-400">Cargando películas...</span>
      </div>
    );
  }

  if (error) {
    return <div className="flex items-center justify-center py-16 text-red-500">Error cargando películas</div>;
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-slate-500">
        <span className="text-xl mb-2">No hay películas disponibles</span>
      </div>
    );
  }

  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-slate-950 border-b border-white-7">
            <tr>
              <th className="px-4 py-3 text-left text-xs font-bold text-slate-400 uppercase tracking-wider">Portada</th>
              <th className="px-4 py-3 text-left text-xs font-bold text-slate-400 uppercase tracking-wider">Título</th>
              <th className="px-4 py-3 text-left text-xs font-bold text-slate-400 uppercase tracking-wider">Año</th>
              <th className="px-4 py-3 text-left text-xs font-bold text-slate-400 uppercase tracking-wider">Género</th>
              <th className="px-4 py-3 text-left text-xs font-bold text-slate-400 uppercase tracking-wider">Optimizada</th>
              <th className="px-4 py-3 text-right text-xs font-bold text-slate-400 uppercase tracking-wider">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white-7">
            {data.items.map((item) => (
              <tr key={item.id} className="hover:bg-slate-950 transition-colors">
                <td className="px-4 py-3">
                  {item.poster ? (
                    <img
                      src={item.poster}
                      alt={item.title}
                      className="w-16 h-24 object-cover rounded border border-white-7"
                    />
                  ) : (
                    <div className="w-16 h-24 bg-slate-800 border border-white-7 rounded flex items-center justify-center">
                      <span className="text-slate-500 text-xs">Sin portada</span>
                    </div>
                  )}
                </td>
                <td className="px-4 py-3">
                  <span className="font-medium text-white truncate block max-w-xs">{item.title}</span>
                </td>
                <td className="px-4 py-3 text-slate-400">{item.year || "—"}</td>
                <td className="px-4 py-3 text-slate-400 truncate max-w-xs">{item.genre || "—"}</td>
                <td className="px-4 py-3">
                  {item.is_optimized ? (
                    <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-green-900/30 text-green-400">
                      <span className="w-1.5 h-1.5 rounded-full bg-green-400" />
                      Optimizada
                    </span>
                  ) : (
                    <span className="text-slate-500 text-sm">No</span>
                  )}
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="flex items-center justify-end gap-2">
                    <button
                      onClick={() => onEdit(item.id)}
                      className="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-amber-900/20 transition-colors"
                      title="Editar"
                    >
                      <Edit size={16} />
                    </button>
                    <button
                      onClick={() => onDelete(item.id, item.title)}
                      disabled={deletePending === item.id}
                      className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-900/20 transition-colors disabled:opacity-50"
                      title="Eliminar"
                    >
                      {deletePending === item.id ? (
                        <Loader2 size={16} className="animate-spin" />
                      ) : (
                        <Trash2 size={16} />
                      )}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="px-4 py-3 border-t border-white-7 flex items-center justify-between">
          <span className="text-sm text-slate-400">
            Página {Math.floor(offset / limit) + 1} de {totalPages} — {data?.total} películas
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => window.location.href = window.location.href.replace(/[?&]offset=\d+/, `?offset=${Math.max(0, offset - limit)}`)}
              disabled={offset === 0 || isLoading}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft size={18} />
            </button>
            <button
              onClick={() => window.location.href = window.location.href.replace(/[?&]offset=\d+/, `?offset=${offset + limit}`)}
              disabled={Math.floor(offset / limit) + 1 >= totalPages || isLoading}
              className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRight size={18} />
            </button>
          </div>
        </div>
      )}
    </>
  );
}