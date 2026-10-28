import AdminLayout from "../../layout";
import { Film, Tv, Sparkles, Download } from "lucide-react";
export default function OptimizePage() {
  return (
    <AdminLayout>
      <div className="space-y-8">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Optimizador</span>
            <h1 className="page-heading">Optimizador de Video</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4"></div>
        </div>

        <p className="text-slate-400">Optimiza videos para streaming y almacenamiento.</p>
        <div className="bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-20 rounded-2xl p-8 shadow-lg shadow-black-20">
          <h3 className="font-bold text-slate-100 mb-4 flex items-center gap-2"><Sparkles size={20} className="text-amber-400" /> Estado del optimizador</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              { title: "Procesos activos", val: "0", color: "text-slate-200" },
              { title: "Pendientes", val: "3", color: "text-amber-400" },
              { title: "Completados hoy", val: "127", color: "text-green-400" },
            ].map(s => (
              <div key={s.title} className="p-4 rounded-xl bg-gradient-to-b from-slate-950/50 to-slate-900/50 border border-amber-900/10">
                <div className="text-sm text-slate-400">{s.title}</div>
                <div className={`text-2xl font-black ${s.color}`}>{s.val}</div>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-20 rounded-2xl p-6 shadow-lg shadow-black-20">
          <h3 className="font-bold text-slate-100">Cola de tareas</h3>
          <div className="text-sm text-slate-400 mt-2">La optimización de videos está lista para ejecutarse.</div>
        </div>
      </div>
    </AdminLayout>
  );
}