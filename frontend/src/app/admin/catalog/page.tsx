"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import AdminLayout from "@/components/AdminLayout";
import { Film, Tv, Search, Plus, Edit, Trash2, Loader2, ChevronLeft, ChevronRight, Filter } from "lucide-react";

interface MovieItem {
  id: string;
  title: string;
  year?: number | null;
  genre?: string | null;
  is_optimized?: boolean;
  poster?: string | null;
}

interface SerieItem {
  id: string;
  name: string;
  year_start?: number | null;
  year_end?: number | null;
  genre?: string | null;
  poster?: string | null;
}

interface PageResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

function useMovies(limit: number, offset: number, query?: string) {
  return useQuery({
    queryKey: ["admin-movies", limit, offset, query],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
      if (query) params.set("q", query);
      const data = await apiClient.get<PageResponse<MovieItem>>(`/catalog/movies?${params.toString()}`);
      return data;
    },
  });
}

function useSeries(limit: number, offset: number, query?: string) {
  return useQuery({
    queryKey: ["admin-series", limit, offset, query],
    queryFn: async () => {
      const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
      if (query) params.set("q", query);
      const data = await apiClient.get<PageResponse<SerieItem>>(`/catalog/series?${params.toString()}`);
      return data;
    },
  });
}

function useDeleteMovie() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/catalog/movies/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-movies"] });
    },
  });
}

function useDeleteSerie() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiClient.delete(`/catalog/series/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-series"] });
    },
  });
}

type MediaType = "movie" | "serie";

interface AdminCatalogPageProps {
  params?: { tab?: string };
}

export default function AdminCatalogPage({ params }: AdminCatalogPageProps) {
  const [activeTab, setActiveTab] = useState<MediaType>((params?.tab as MediaType) || "movie");
  const [searchQuery, setSearchQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [isSearching, setIsSearching] = useState(false);

  const limit = pageSize;
  const offset = (currentPage - 1) * pageSize;

  // Debounce search
  const debounceTimer = useRef<NodeJS.Timeout | null>(null);
  useEffect(() => {
    if (debounceTimer.current) clearTimeout(debounceTimer.current);
    debounceTimer.current = setTimeout(() => {
      setDebouncedQuery(searchQuery);
      setCurrentPage(1);
    }, 300);
    return () => { if (debounceTimer.current) clearTimeout(debounceTimer.current); };
  }, [searchQuery]);

  const moviesQuery = useMovies(limit, offset, debouncedQuery);
  const seriesQuery = useSeries(limit, offset, debouncedQuery);
  const deleteMovie = useDeleteMovie();
  const deleteSerie = useDeleteSerie();

  const currentQuery = activeTab === "movie" ? moviesQuery : seriesQuery;
  const deleteMutation = activeTab === "movie" ? deleteMovie : deleteSerie;

  const totalPages = Math.ceil((currentQuery.data?.total || 0) / pageSize);

  const handleSearch = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    setDebouncedQuery(searchQuery);
    setCurrentPage(1);
  }, [searchQuery]);

  const handleDelete = async (id: string, title: string) => {
    if (!window.confirm(`¿Eliminar "${title}"? Esta acción no se puede deshacer.`)) return;
    await deleteMutation.mutateAsync(id);
  };

  const goToPage = (page: number) => {
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page);
    }
  };

  const handleCreate = () => {
    // Navegar a formulario de creación
    window.location.href = `/admin/catalog/${activeTab}/create`;
  };

  const handleEdit = (id: string) => {
    window.location.href = `/admin/catalog/${activeTab}/edit/${id}`;
  };

  return (
    <AdminLayout>
      <div className="space-y-6">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Administración</span>
            <h1 className="page-heading">Catálogo - {activeTab === "movie" ? "Películas" : "Series"}</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-3">
            <button
              onClick={handleCreate}
              className="btn-primary flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-medium transition-colors"
            >
              <Plus size={18} /> Nueva {activeTab === "movie" ? "Película" : "Serie"}
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-900 border border-white-7 rounded-lg p-1">
          <button
            onClick={() => setActiveTab("movie")}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeTab === "movie"
                ? "bg-amber-600 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Film size={16} /> Películas
          </button>
          <button
            onClick={() => setActiveTab("serie")}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              activeTab === "serie"
                ? "bg-amber-600 text-white"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Tv size={16} /> Series
          </button>
        </div>

        {/* Search and filters */}
        <form onSubmit={handleSearch} className="flex gap-3">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={18} />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Buscar por título..."
              className="w-full bg-slate-900 border border-white-7 rounded-lg pl-10 pr-4 py-2 text-white placeholder-slate-500 focus:outline-none focus:border-amber-400"
            />
          </div>
          <Filter className="text-slate-500" size={20} />
        </form>

        {/* Table */}
        <div className="bg-slate-900 border border-white-7 rounded-xl overflow-hidden">
          {currentQuery.isLoading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-amber-400" />
              <span className="ml-3 text-slate-400">Cargando {activeTab === "movie" ? "películas" : "series"}...</span>
            </div>
          ) : currentQuery.error ? (
            <div className="flex items-center justify-center py-16 text-red-500">
              Error cargando {activeTab === "movie" ? "películas" : "series"}
            </div>
          ) : currentQuery.data && currentQuery.data.items.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-slate-500">
              <span className="text-xl mb-2">No hay {activeTab === "movie" ? "películas" : "series"} disponibles</span>
              <button onClick={handleCreate} className="btn-primary mt-4">
                <Plus size={16} className="mr-2" /> Crear la primera
              </button>
            </div>
          ) : (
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
                    {currentQuery.data!.items.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-950 transition-colors">
                        <td className="px-4 py-3">
                          {item.poster ? (
                            <img
                              src={item.poster}
                              alt={activeTab === "movie" ? (item as MovieItem).title : (item as SerieItem).name}
                              className="w-16 h-24 object-cover rounded border border-white-7"
                            />
                          ) : (
                            <div className="w-16 h-24 bg-slate-800 border border-white-7 rounded flex items-center justify-center">
                              <span className="text-slate-500 text-xs">Sin portada</span>
                            </div>
                          )}
                        </td>
                        <td className="px-4 py-3">
                          <span className="font-medium text-white truncate block max-w-xs">
                            {activeTab === "movie" ? (item as MovieItem).title : (item as SerieItem).name}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-400">
                          {activeTab === "movie"
                            ? (item as MovieItem).year || "—"
                            : (item as SerieItem).year_start ? `${(item as SerieItem).year_start}${ (item as SerieItem).year_end ? ` - ${(item as SerieItem).year_end}` : "" }` : "—"}
                        </td>
                        <td className="px-4 py-3 text-slate-400 truncate max-w-xs">
                          {activeTab === "movie" ? (item as MovieItem).genre : (item as SerieItem).genre || "—"}
                        </td>
                        <td className="px-4 py-3">
                          {activeTab === "movie" && (item as MovieItem).is_optimized ? (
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
                              onClick={() => handleEdit(item.id)}
                              className="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-amber-900/20 transition-colors"
                              title="Editar"
                            >
                              <Edit size={16} />
                            </button>
                            <button
                              onClick={() => handleDelete(item.id, activeTab === "movie" ? (item as MovieItem).title : (item as SerieItem).name)}
                              disabled={deleteMutation.isPending}
                              className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-900/20 transition-colors disabled:opacity-50"
                              title="Eliminar"
                            >
                              {deleteMutation.isPending ? (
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

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="px-4 py-3 border-t border-white-7 flex items-center justify-between">
                  <span className="text-sm text-slate-400">
                    Página {currentPage} de {totalPages} — {currentQuery.data?.total} {activeTab === "movie" ? "películas" : "series"}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => goToPage(currentPage - 1)}
                      disabled={currentPage === 1 || currentQuery.isLoading}
                      className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                    >
                      <ChevronLeft size={18} />
                    </button>
                    <button
                      onClick={() => goToPage(currentPage + 1)}
                      disabled={currentPage === totalPages || currentQuery.isLoading}
                      className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                    >
                      <ChevronRight size={18} />
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </AdminLayout>
  );
}