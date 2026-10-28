import AdminLayout from "../../layout";
import Link from "next/link";
import { Film } from "lucide-react";
export default function SyncPage() {
  return (
    <AdminLayout>
      <div className="space-y-8">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Sincronizar</span>
            <h1 className="page-heading">Sincronizar Catálogo</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4"></div>
        </div>

        <p className="text-slate-400">Sincroniza el catálogo con proveedores externos.</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { label: "Películas", href: "/catalog", icon: Film },
            { label: "Series", href: "/series", icon: Film },
            { label: "Todos", href: "/catalog", icon: Film },
          ].map(s => (
            <Link key={s.label} href={s.href} className="group flex flex-col items-center gap-3 p-6 rounded-2xl border border-amber-900-20 bg-gradient-to-br from-slate-900/50 to-slate-950/50 hover:border-amber-500/50 hover:from-slate-800 hover:text-amber-200 transition-all shadow-lg shadow-black-20">
              <s.icon size={32} className="text-amber-400 group-hover:text-amber-200 transition-colors" />
              <span className="font-bold text-slate-200 group-hover:text-amber-300">{s.label}</span>
            </Link>
          ))}
        </div>
        <div className="bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-20 rounded-2xl p-6 shadow-lg shadow-black-20">
          <h3 className="font-bold text-slate-100 mb-3 flex items-center gap-2">Estado de sincronización</h3>
          <div className="text-sm text-slate-400 space-y-2 mt-2"><div className="flex justify-between"><span>Última sincronización</span><span className="text-amber-300">Pendiente</span></div><div className="flex justify-between"><span>Proveedor activo</span><span className="text-amber-300">Ninguno</span></div></div>
        </div>
      </div>
    </AdminLayout>
  );
}
