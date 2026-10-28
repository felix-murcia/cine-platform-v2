import AdminLayout from "./layout";
import Link from "next/link";
import { Film, Tv, Sparkles, Download } from "lucide-react";
export default function HomePage() {
  return (
    <AdminLayout>
      <div className="space-y-8">
        <div>
          <h1 className="text-4xl md:text-6xl font-black text-transparent bg-clip-text bg-gradient-to-r from-amber-100 via-amber-300 to-amber-500 tracking-tighter leading-none">CINE <span className="text-amber-400">V2</span></h1>
          <p className="text-slate-400 mt-2 text-lg">Plataforma de catálogo multimedia. Admin: Panel central.</p>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Link href="/catalog" className="group relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 to-amber-950 border border-amber-900/20 p-8 shadow-2xl shadow-black/60 hover:border-amber-400/50 transition-all">
            <Film size={48} className="text-amber-300 mb-4 drop-shadow-lg" />
            <h2 className="text-2xl font-black text-amber-100 mb-2">Catálogo — Películas</h2>
            <p className="text-slate-300">Ver catálogo completo con búsqueda por título, género y año.</p>
          </Link>
          <Link href="/series" className="group relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900/20 p-8 shadow-2xl shadow-black/60 hover:border-amber-400/50 transition-all">
            <Tv size={48} className="text-amber-300 mb-4 drop-shadow-lg" />
            <h2 className="text-2xl font-black text-amber-100 mb-2">Catálogo — Series</h2>
            <p className="text-slate-300">Explora series por temporada, episodio y género.</p>
          </Link>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { title: "Admin", desc: "Panel de administración", href: "/admin", icon: Sparkles },
            { title: "Sincronizar", desc: "Sincronizar catálogo", href: "/admin/sync", icon: Download },
            { title: "Descargas", desc: "Gestionar torrents", href: "/admin/downloads", icon: Download },
            { title: "Optimizador", desc: "Optimizar videos", href: "/admin/optimize", icon: Sparkles },
          ].map(s => (
            <Link key={s.title} href={s.href} className="p-6 rounded-2xl border border-amber-900/20 bg-gradient-to-b from-slate-900/60 to-slate-950/60 hover:border-amber-400/50 hover:bg-gradient-to-b hover:from-slate-800/60 hover:to-slate-900/60 transition-all shadow-lg shadow-black/20">
              <s.icon size={28} className="text-amber-400 mb-3" />
              <h3 className="font-black text-amber-100">{s.title}</h3>
              <p className="text-sm text-slate-400">{s.desc}</p>
            </Link>
          ))}
        </div>
      </div>
    </AdminLayout>
  );
}
