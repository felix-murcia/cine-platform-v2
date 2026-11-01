"use client";

export const dynamic = 'force-dynamic'
import { useState } from "react";
import { apiClient } from "@/lib/api";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);

  const handleSearch = async () => {
    if (!query.trim()) return;
    const data = await apiClient.get("/api/v1/search?q=" + encodeURIComponent(query) + "&limit=20");
    setResults(Array.isArray(data) ? data : []);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-amber-950 text-slate-100 font-inter">
      <header className="border-b border-amber-900-20 bg-gradient-to-r from-slate-950-80 to-slate-900-60 backdrop-blur-md sticky top-0 z-30 shadow-md shadow-black-20 px-6 lg:px-8 py-4">
        <h1 className="text-2xl font-playfair font-bold text-amber-100 tracking-tighter">🔍 Buscar y Descargar</h1>
      </header>
      <main className="flex-1 px-4 lg:px-8 py-8 max-w-5xl mx-auto w-full">
        <div className="mb-6 rounded-xl bg-slate-950 border border-amber-900-20 p-5 shadow-lg shadow-black-20">
          <div className="flex gap-3">
            <div className="w-full sm:w-auto">
              <select className="w-full bg-slate-800 border border-amber-900-30 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-400">
                <option value="">Todas las categorías</option>
                <option value="Movies">Movies</option>
                <option value="Sci-Fi">Sci-Fi</option>
                <option value="Action">Action</option>
              </select>
            </div>
            <div className="flex-1 sm:w-auto">
              <input
                type="text"
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder="Buscar película (ej: The Matrix 1999)..."
                className="bg-slate-800 border border-amber-900-30 rounded-lg px-3 py-2 text-slate-100 focus:outline-none focus:border-amber-400"
                aria-label="Buscar película"
                autoComplete="off"
              />
            </div>
            <button
              onClick={handleSearch}
              className="bg-amber-600 hover:bg-amber-500 text-white font-medium px-5 py-2 rounded-lg transition-colors"
            >
              Buscar
            </button>
          </div>
        </div>
        {query.trim() && results.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
            {results.map((item: any, i: number) => (
              <div key={i} className="group rounded-xl bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-20 p-4 shadow-lg shadow-black-20 hover:border-amber-400-50 transition-all cursor-pointer">
                <h3 className="font-medium text-amber-100 line-clamp-2">{item.title || "Sin título"}</h3>
                <p className="text-xs text-slate-400 line-clamp-1 mt-1">{item.year || item.publish_date || "Sin fecha"}</p>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}