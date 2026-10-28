"use client";
import AdminLayout from "@/components/AdminLayout";
import { Film, Tv, RefreshCw, Sparkles, Download } from "lucide-react";

const statCards = [
  { title: "Películas", subtitle: "En catálogo", value: 142, icon: Film },
  { title: "Series", subtitle: "En catálogo", value: 38, icon: Tv },
  { title: "Usuarios", subtitle: "Registrados", value: 1210, icon: RefreshCw },
  { title: "Jobs activos", subtitle: "Optimizando", value: 0, icon: Sparkles },
  { title: "Downloads", subtitle: "Activos", value: 3, icon: Download },
];

export default function AdminManagePage() {
  return (
    <AdminLayout>
      <div className="space-y-8">
        {/* Page topbar */}
        <div className="page-topbar">
          <div className="page-topbar-left">
            <h1 className="flex items-center gap-3 text-3xl font-playfair font-bold text-amber-100">
              <RefreshCw size={24} className="text-amber-300" />
              Panel de Administración
            </h1>
            <p className="text-slate-400">admin@cine.local</p>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <button className="refresh-btn flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-slate-900 to-slate-950 border border-amber-900-30 text-amber-200 hover:bg-amber-900-20 hover:text-amber-300 transition-colors">
              <RefreshCw size={16} className="animate-spin" />
              Actualizar
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          {statCards.map(s => (
            <div key={s.title} className="stat-card p-6 rounded-2xl bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-30 shadow-lg shadow-black-20 text-center">
              <div className="stat-icon w-12 h-12 mx-auto rounded-xl bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center mb-3">
                <s.icon size={22} className="text-slate-950" />
              </div>
              <h3 className="text-3xl font-black text-amber-100">{s.value}</h3>
              <p className="font-medium text-slate-200 mt-1">{s.title}</p>
              <p className="text-xs text-slate-500">{s.subtitle}</p>
            </div>
          ))}
        </div>

        <div className="admin-section">
          <h2 className="text-xl font-bold text-amber-100 mb-4 flex items-center gap-2"><Download size={16} /> Estado de Servicios</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {["Transmission", "Base de Datos", "Disco", "Prowlarr", "Jackett", "FFmpeg API"].map(s => (
              <div key={s} className="service-card p-4 rounded-xl bg-gradient-to-br from-slate-900 to-slate-950 border border-amber-900-30 shadow-lg shadow-black-20 flex items-center justify-between">
                <strong className="text-slate-200">{s}</strong>
                <span className="service-dot w-2 h-2 rounded-full bg-amber-400 animate-pulse"></span>
              </div>
            ))}
          </div>
        </div>

        <div className="admin-section">
          <h2 className="text-xl font-bold text-amber-100 mb-4 flex items-center gap-2"><Tv size={16} /> Optimizaciones</h2>
          <div className="tabs flex border-b border-amber-900-30 mb-4 gap-2">
            <button className="tab-btn px-4 py-2 rounded-t-xl bg-amber-900-20 text-amber-200 font-medium">Activos</button>
            <button className="tab-btn px-4 py-2 rounded-t-xl text-slate-400 hover:text-amber-200 transition-colors">Historial</button>
          </div>
          <div className="jobs-list text-center py-12 text-slate-400">
            <p>Sin jobs activos.</p>
          </div>
        </div>
      </div>
    </AdminLayout>
  );
}
