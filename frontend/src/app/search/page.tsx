"use client";

import { useState, useCallback } from "react";
import { apiClient } from "@/lib/api";
import { Film, Sparkles, Download } from "lucide-react";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [searchMode, setSearchMode] = useState("search"); // "search" | "url"
  const [categories, setCategories] = useState<string[]>([""]);
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [currentDownload, setCurrentDownload] = useState<any>(null);

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      setQuery(e.target.value);
    },
    []
  );

  const toggleMode = useCallback(() => {
    setSearchMode(prev => prev === "search" ? "url" : "search");
  }, []);

  const handleSearch = useCallback(async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      // For now use the existing search API; URL mode can use OMDB/FFmpeg later
      const data = await apiClient.get<any>(
        `/api/v1/search?q=${encodeURIComponent(query)}&limit=20&indexer=prowlarr`
      );
      setResults(Array.isArray(data) ? data : []);
    } catch (e) {
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, [query]);

  const handleDownload = useCallback(async (item: any) => {
    setCurrentDownload(item);
    setShowModal(true);
    // In v2 we can call the download API
    try {
      await apiClient.post("/api/v1/downloads/torrents", {
        source: item.magnet_url || item.torrent_url,
        category: item.categories?.[0] || "Películas",
      });
    } catch (e) {
      // ignore download errors for now
    }
  }, []);

  const closeModal = useCallback(() => {
    setShowModal(false);
    setCurrentDownload(null);
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-amber-950 text-slate-100 font-inter">
      <header className="border-b border-amber-900/20 bg-gradient-to-r from-slate-950/80 to-slate-900/60 backdrop-blur-md sticky top-0 z-30 shadow-md shadow-black/20 px-6 lg:px-8 py-4">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <h1 className="text-2xl font-playfair font-bold text-amber-100 tracking-tighter">
            🔍 {searchMode === "search" ? "Buscar y Descargar" : "URL Directa"}
          </h1>
          <button
            onClick={toggleMode}
            className="flex items-center gap-2 rounded-lg px-4 py-2 text-sm text-amber-200 hover:bg-amber-900/30 transition-colors"
            aria-label={searchMode === "search" ? "Modo URL directa" : "Modo búsqueda"}
          >
            {searchMode === "search" ? "🔗" : "🔎"}
          </button>
        </div>
      </header>

      <main className="flex-1 px-4 lg:px-8 py-8 max-w-5xl mx-auto w-full">
        {/* Search Mode Tabs */}
        <div className="mb-6 rounded-xl bg-gradient-to-b from-slate-900 to-slate-950 border border-amber-900/20 p-4 shadow-lg shadow-black/20">
          <div className="flex gap-2" role="tablist">
            <button
              onClick={() => setSearchMode("search")}
              className={searchMode === "search" 
                ? "bg-amber-900/20 text-amber-200 font-medium px-4 py-2 rounded-lg"
                : "text-amber-300 hover:text-amber-200 transition-colors px-4 py-2 rounded-lg"
              }
              aria-selected={searchMode === "search"}
            >
              🔎 Buscar película
            </button>
            <button
              onClick={() => setSearchMode("url")}
              className={searchMode === "url"
                ? "bg-amber-900/20 text-amber-200 font-medium px-4 py-2 rounded-lg"
                : "text-amber-300 hover:text-amber-200 transition-colors px-4 py-2 rounded-lg"
              }
              aria-selected={searchMode === "url"}
            >
              🔗 URL directa
            </button>
          </div>
        </div>

        {/* Search Form */}
        <div className="mb-6 rounded-xl bg-slate-950 border border-amber-900/20 p-5 shadow-lg shadow-black/20">
          <div className="flex gap-3">
            {/* Category selector */}
            <div className="w-full sm:w-auto">
              <select
                className="w-full bg-slate-800 border border-amber-900/30 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-400"
                onChange={(e) => /* handle category */}
              >
                <option value="">Todas las categorías</option>
                <option value="Movies">Movies</option>
                <option value="Sci-Fi">Sci-Fi</option>
                <option value="Action">Action</option>
              </select>
            </div>

            {/* Search input */}
            <div className="flex-1 sm:w-auto">
              <input
                type="text"
                value={query}
                onChange={handleChange}
                placeholder="Buscar película (ej: The Matrix 1999)..."
                className="bg-slate-800 border border-amber-900/30 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-400"
                aria-label="Buscar película"
                disabled={loading}
                autoComplete="off"
              />
            </div>

            {/* Search button */}
            <button
              onClick={handleSearch}
              disabled={loading}
              className="bg-amber-600 hover:bg-amber-500 text-white font-medium px-5 py-2 rounded-lg transition-colors flex items-center gap-2"
              aria-label="Buscar"
            >
              {loading ? (
                <span className="animate-spin h-4 w-4" />
              ) : (
                <span>Buscar</span>
              )}
            </button>
          </div>
        </div>

        {/* Results Grid */}
        {query.trim() && (
          <div className="mb-6 rounded-xl bg-slate-950 border border-amber-900/20 p-5 shadow-lg shadow-black/20">
            {loading ? (
              <div className="text-center py-8">
                <span className="animate-spin h-8 w-8 mx-auto text-amber-400" />
                <p className="mt-2 text-slate-400">Buscando...</p>
              </div>
            ) : results.length === 0 ? (
              <div className="text-center py-8 text-slate-500">
                No se encontraron resultados para &ldquo;{query}&rdquo;
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
                {results.map((item: any) => (
                  <div
                    key={item.guid || item.id || item.title}
                    className="group rounded-xl bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900/20 p-4 shadow-lg shadow-black/20 hover:border-amber-400/50 transition-all cursor-pointer"
                    onClick={() => handleDownload(item)}
                  >
                    <div className="h-32 bg-slate-800 rounded-lg overflow-hidden mb-3">
                      <img
                        src={item.poster || "/placeholder-poster.jpg"}
                        alt={item.title}
                        className="w-full h-full object-cover group-hover:opacity-90 transition-opacity"
                      />
                    </div>
                    <h3 className="font-medium text-amber-100 line-clamp-2 group-hover:text-amber-200 transition-colors">
                      {item.title}
                    </h3>
                    <p className="text-xs text-slate-400 line-clamp-1 mt-1">
                      {item.year || item.publish_date || "Sin fecha"}
                    </p>
                    <p className="text-amber-300 text-sm mt-1">
                      {item.size ? `${Math.round(item.size / 1024 / 1024)} MB` : "Tamaño no disponible"}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Download Modal */}
        {showModal && currentDownload && (
          <div
            id="download-modal"
            className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            role="dialog"
            aria-modal="true"
          >
            <div className="bg-slate-900 border border-amber-900/30 rounded-2xl w-full max-w-md mx-8 transform scale-95 opacity-100 transition-all duration-300 shadow-2xl shadow-black/50">
              <div className="flex items-center justify-between px-6 py-4 border-b border-amber-900/20">
                <h2 id="modal-title" className="text-xl font-bold text-amber-100">
                  ⬇️ {currentDownload.title} en progreso
                </h2>
                <button onClick={closeModal} className="text-slate-400 hover:text-amber-300" aria-label="Cerrar">
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M18 6L6 18M6 6l12 12"/>
                  </svg>
                </button>
              </div>
              <div className="p-6">
                <div className="text-sm text-slate-400 mb-2">Información de la descarga</div>
                <p className="text-slate-300 mb-3 line-clamp-2">
                  {currentDownload.title} ({currentDownload.year || "Sin fecha"})
                </p>
                <p className="text-slate-400 mb-3">Categoría: {currentDownload.categories?.[0] || "Películas"}</p>

                <div className="mb-4">
                  <p className="text-xs text-slate-500 mb-1">Progreso</p>
                  <div className="bg-slate-800 rounded-full h-2.5 overflow-hidden">
                    <div
                      className="bg-amber-500 h-2.5 rounded-full transition-width duration-500"
                      style={{ width: "0%" }}
                    />
                  </div>
                  <p className="text-xs text-slate-400 text-center mt-1">0%</p>
                </div>

                <div className="mb-4">
                  <p className="text-xs text-slate-500 mb-1">Velocidad</p>
                  <p className="text-amber-400 text-sm">0 B/s</p>
                </div>

                <div className="mb-4">
                  <p className="text-xs text-slate-500 mb-1">Tiempo restante</p>
                  <p className="text-slate-400 text-sm">--</p>
                </div>

                <div className="flex gap-3 mt-4">
                  <button
                    onClick={closeModal}
                    className="flex-1 bg-slate-800 border border-amber-900/30 rounded-lg px-4 py-2 text-sm text-amber-200 hover:bg-amber-900/20 transition-colors"
                  >
                    Cancelar
                  </button>
                  <button
                    onClick={() => {
                      // Close modal after "download"
                      closeModal();
                    }}
                    className="flex-1 bg-amber-600 hover:bg-amber-500 text-white rounded-lg px-4 py-2 text-sm font-medium transition-colors"
                  >
                    Descargar
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}