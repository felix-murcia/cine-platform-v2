import AdminLayout from "@/components/AdminLayout";
import { RefreshCw } from "lucide-react";
export const dynamic = 'force-dynamic'

export default function AdminPage() {
  return (
    <AdminLayout>
      <div className="space-y-8">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Panel Admin</span>
            <h1 className="page-heading">Panel de Administración</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <button className="refresh-btn flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-slate-900 to-slate-950 border border-amber-900-30 text-amber-200 hover:bg-amber-900-20 hover:text-amber-300 transition-colors">
              <RefreshCw size={16} className="animate-spin" />
              Actualizar
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-8">
          {[
            { title: "Películas", val: "142", label: "En catálogo" },
            { title: "Series", val: "38", label: "En catálogo" },
            { title: "Usuarios", val: "1.210", label: "Registrados" },
          ].map(s => (
            <div key={s.title} className="flex-1 min-w-[180px] bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
              <div className="text-3xl font-black text-amber-300">{s.val}</div>
              <div className="font-bold text-slate-200">{s.title}</div>
              <div className="text-sm text-slate-500">{s.label}</div>
            </div>
          ))}
        </div>
      </div>
    </AdminLayout>
  );
}
