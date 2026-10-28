import AdminLayout from "../layout";
import { RefreshCw } from "lucide-react";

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

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[
            { title: "Películas", val: "142", label: "En catálogo" },
            { title: "Series", val: "38", label: "En catálogo" },
            { title: "Usuarios", val: "1.210", label: "Registrados" },
          ].map(s => (
            <div key={s.title} className="bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-20 rounded-2xl p-6 shadow-lg shadow-black-20">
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
