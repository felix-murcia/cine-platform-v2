"use client";
import AdminLayout from "../layout";
import Link from "next/link";
export default function CatalogPage() {
  const movies = [
    { title: "Inception", genre: "Ciencia Ficción", year: 2010, id: "m1" },
    { title: "The Matrix", genre: "Ciencia Ficción", year: 1999, id: "m2" },
    { title: "Dune", genre: "Sci-Fi", year: 2021, id: "m3" },
  ];
  return (
    <AdminLayout>
      <div className="space-y-4">
        <h2 className="text-3xl font-black text-amber-100">Películas</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {movies.map(m => (
            <Link key={m.id} href={`/movies/${m.id}`} className="group p-6 rounded-2xl border border-amber-900/20 bg-gradient-to-br from-slate-900 to-slate-950 shadow-lg shadow-black/20 hover:border-amber-400/50 transition-all">
              <h3 className="text-lg font-black text-amber-100 group-hover:text-amber-300">{m.title}</h3>
              <div className="text-sm text-slate-400">{m.genre} • {m.year}</div>
            </Link>
          ))}
        </div>
      </div>
    </AdminLayout>
  );
}
