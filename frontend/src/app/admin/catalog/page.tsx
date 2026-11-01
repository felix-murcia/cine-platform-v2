"use client";

export const dynamic = 'force-dynamic'
import { useState, useCallback, useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import AdminLayout from "@/components/AdminLayout";
import { AdminGuard } from "@/components/AdminGuard";
import { Film, Tv, Plus, Loader2 } from "lucide-react";
import { AdminMovieList } from "@/components/AdminMovieList";
import { AdminSerieList } from "@/components/AdminSerieList";
import { SearchBar } from "@/components/SearchBar";

type MediaType = "movie" | "serie";

interface AdminCatalogPageProps {
  params?: { tab?: string };
}

function AdminCatalogContent({ params }: AdminCatalogPageProps) {
  const [activeTab, setActiveTab] = useState<MediaType>((params?.tab as MediaType) || "movie");
  const [searchQuery, setSearchQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [deletePendingId, setDeletePendingId] = useState<string | null>(null);
  const queryClient = useQueryClient();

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

  const handleSearch = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    setDebouncedQuery(searchQuery);
    setCurrentPage(1);
  }, [searchQuery]);

  const handleCreate = useCallback(() => {
    window.location.href = `/admin/catalog/${activeTab}/create`;
  }, [activeTab]);

  const handleEdit = useCallback((id: string) => {
    window.location.href = `/admin/catalog/${activeTab}/edit/${id}`;
  }, [activeTab]);

  const handleDelete = useCallback(async (id: string, title: string) => {
    if (!window.confirm(`¿Eliminar "${title}"? Esta acción no se puede deshacer.`)) return;
    setDeletePendingId(id);
    try {
      if (activeTab === "movie") {
        await apiClient.delete(`/catalog/movies/${id}`);
      } else {
        await apiClient.delete(`/catalog/series/${id}`);
      }
      queryClient.invalidateQueries({ queryKey: [`admin-${activeTab}s`] });
    } finally {
      setDeletePendingId(null);
    }
  }, [activeTab, queryClient]);

  const goToPage = useCallback((page: number) => {
    if (page >= 1) {
      setCurrentPage(page);
    }
  }, []);

  const totalPages = Math.ceil((0) / pageSize); // Placeholder, actual computed in child components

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

        {/* Search */}
        <SearchBar
          value={searchQuery}
          onChange={setSearchQuery}
          onSubmit={handleSearch}
          placeholder="Buscar por título..."
        />

        {/* List */}
        <div className="bg-slate-900 border border-white-7 rounded-xl overflow-hidden">
          {activeTab === "movie" ? (
            <AdminMovieList
              limit={limit}
              offset={offset}
              query={debouncedQuery}
              onEdit={handleEdit}
              onDelete={handleDelete}
              deletePending={deletePendingId}
            />
          ) : (
            <AdminSerieList
              limit={limit}
              offset={offset}
              query={debouncedQuery}
              onEdit={handleEdit}
              onDelete={handleDelete}
              deletePending={deletePendingId}
            />
          )}
        </div>
      </div>
    </AdminLayout>
  );
}

export default function AdminCatalogPage({ params }: AdminCatalogPageProps) {
  return (
    <AdminGuard>
      <AdminCatalogContent params={params} />
    </AdminGuard>
  );
}