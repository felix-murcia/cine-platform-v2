import AdminLayout from "@/components/AdminLayout";
import Link from "next/link";
export const dynamic = 'force-dynamic'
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
        <div className="flex flex-wrap gap-6">
          {[
            { label: "Películas", href: "/catalog", icon: Film },
            { label: "Series", href: "/series", icon: Film },
            { label: "Todos", href: "/catalog", icon: Film },
          ].map(s => (
            <Link key={s.label} href={s.href} className="flex-1 min-w-[160px] flex flex-col items-center gap-3 p-6 bg-slate-900 border border-white-7 rounded-none shadow-md hover:border-amber-500-50 transition-colors">
              <s.icon size={32} className="text-amber-400" />
              <span className="font-bold text-slate-200">{s.label}</span>
            </Link>
          ))}
        </div>
        <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
          <h3 className="font-bold text-slate-100 mb-3 flex items-center gap-2">Estado de sincronización</h3>
          <div className="text-sm text-slate-400 space-y-2 mt-2"><div className="flex justify-between"><span>Última sincronización</span><span className="text-amber-300">Pendiente</span></div><div className="flex justify-between"><span>Proveedor activo</span><span className="text-amber-300">Ninguno</span></div></div>
        </div>
      </div>
    </AdminLayout>
  );
}
