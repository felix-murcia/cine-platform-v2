"use client";
import AdminLayout from "@/components/AdminLayout";
export const dynamic = 'force-dynamic'
import { Film, Tv, RefreshCw, Sparkles, Download } from "lucide-react";
import { useAuthStore } from '@/stores/authStore';

const statCards = [
  { title: "Películas", subtitle: "En catálogo", value: 142, icon: Film },
  { title: "Series", subtitle: "En catálogo", value: 38, icon: Tv },
  { title: "Usuarios", subtitle: "Registrados", value: 1210, icon: RefreshCw },
  { title: "Jobs activos", subtitle: "Optimizando", value: 0, icon: Sparkles },
  { title: "Downloads", subtitle: "Activos", value: 3, icon: Download },
];

export default function AdminManagePage() {
  const { user } = useAuthStore();
  const displayName = user?.username || user?.email || 'Usuario';
  const userEmail = user?.email || '';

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
            <p className="text-slate-400">{userEmail || displayName}</p>
          </div>
          <div className="page-topbar-right flex items-center gap-4">
            <button className="refresh-btn flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-slate-900 to-slate-950 border border-amber-900-30 text-amber-200 hover:bg-amber-900-20 hover:text-amber-300 transition-colors">
              <RefreshCw size={16} className="animate-spin" />
              Actualizar
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-8">
          {statCards.map(s => (
            <div key={s.title} className="flex-1 min-w-[160px] bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
              <div className="stat-icon w-10 h-10 mx-auto rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center mb-3">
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
          <div className="flex flex-wrap gap-6">
            {["Transmission", "Base de Datos", "Disco", "Prowlarr", "Jackett", "FFmpeg API"].map(s => (
              <div key={s} className="flex-1 min-w-[140px] p-4 bg-slate-900 border border-white-7 rounded-none shadow-md flex items-center justify-between">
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

        {/* Usuarios */}
        <div className="admin-section">
          <h2 className="text-xl font-bold text-amber-100 mb-4 flex items-center gap-2">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" />
            </svg>
            Usuarios
          </h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Usuario</th>
                  <th>Email</th>
                  <th>Registrado</th>
                  <th>Última actividad</th>
                </tr>
              </thead>
              <tbody>
                <tr><td colSpan={5} className="empty-state">Sin usuarios registrados.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AdminLayout>
  );
}
