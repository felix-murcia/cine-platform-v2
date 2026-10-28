"use client";

import { useState, useEffect } from "react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { Film, Tv, RefreshCw, LayoutDashboard, Sparkles, Download } from "lucide-react";

const PRINCIPAL = [
  { label: "Películas", href: "/catalog", icon: Film, tab: "movies" },
  { label: "Series", href: "/series", icon: Tv, tab: "series" },
];

const ADMINISTRACION = [
  { label: "Sincronizar", href: "/admin/sync", icon: RefreshCw },
  { label: "Panel Admin", href: "/admin/manage", icon: LayoutDashboard },
  { label: "Optimizador", href: "/admin/optimize", icon: Sparkles },
  { label: "Descargas", href: "/admin/downloads", icon: Download },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const pathname = usePathname();

  useEffect(() => {
    const onResize = () => setMobileOpen(false);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const navToTab = (tab: string) => {
    if (tab === "movies") window.location.href = "/catalog";
    else if (tab === "series") window.location.href = "/series";
  };

  const activeTab = (tab: string) => pathname === `/${tab}`;

  return (
    <div className="min-h-screen bg-[#0A0A0A] text-[#F2EFE9] font-inter">
      {/* Mobile hamburger */}
      <button
        onClick={() => setMobileOpen((o) => !o)}
        className="lg:hidden fixed top-4 left-4 z-50 bg-amber-700 hover:bg-amber-600 text-white p-2 rounded-lg shadow-lg"
        aria-label={mobileOpen ? "Cerrar menú" : "Abrir menú"}
      >
        <svg width="20" height="14" viewBox="0 0 20 14" fill="none" aria-hidden="true">
          <line x1="0" y1="1" x2="20" y2="1" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="0" y1="7" x2="20" y2="7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="0" y1="13" x2="20" y2="13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 bg-black/60 z-40 lg:hidden backdrop-blur-sm"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed top-0 left-0 h-full bg-[#0D0D0D] border-r border-white/7 z-50 flex flex-col transition-all duration-300 lg:relative w-[260px] shadow-xl shadow-black/50 lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        {/* Collapse button */}
        <div className="relative">
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="absolute right-2 top-4 lg:hidden"
            title={collapsed ? "Expandir menú" : "Colapsar menú"}
            role="button"
            aria-label={collapsed ? "Expandir menú" : "Colapsar menú"}
          >
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <path d={collapsed ? "M9 18l6-6-6-6" : "M15 18l-6-6 6-6"} />
            </svg>
          </button>
        </div>

        {/* Logo */}
        <div className="flex items-center gap-3 px-4 pb-8 border-b border-white/7">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center shrink-0 shadow-md shadow-amber-500/30">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.5" />
              <polygon points="10,8 16,12 10,16" fill="#C9A84C" />
            </svg>
          </div>
          {!collapsed && (
            <h2 className="font-playfair font-black text-xl tracking-tighter text-white">
              Cine<span className="text-amber-400">Platform</span>
            </h2>
          )}
        </div>

        {/* User info */}
        {!collapsed && (
          <div className="px-4 py-4 border-b border-white/7">
            <div className="menu-user-email text-sm font-medium text-amber-200">admin@cine.local</div>
            <div className="menu-user-role text-xs text-slate-400 uppercase tracking-wide">Administrador</div>
          </div>
        )}

        {/* Nav items */}
        <nav className="flex-1 px-2 py-4 overflow-y-auto">
          {!collapsed && (
            <>
              <div className="menu-section-title text-xs font-bold text-slate-500 uppercase tracking-widest px-3 mb-3">
                PRINCIPAL
              </div>
              <div className="flex flex-col gap-0.5">
                {PRINCIPAL.map((n) => (
                  <Link
                    key={n.tab}
                    href={n.href}
                    onClick={(e) => { e.preventDefault(); navToTab(n.tab); }}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-300 hover:bg-white/5 hover:text-amber-300 transition-all ${
                      activeTab(n.tab) ? "bg-white/10 text-amber-400" : ""
                    }`}
                    role="tab"
                    aria-selected={activeTab(n.tab)}
                  >
                    <n.icon size={18} className="text-amber-300 flex-shrink-0" />
                    <span className="menu-item-text">{n.label}</span>
                  </Link>
                ))}
              </div>

              <div className="menu-section-title mt-4">
                <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">
                  ADMINISTRACIÓN
                </div>
                <div className="flex flex-col gap-0.5">
                  {ADMINISTRACION.map((item) => (
                    <Link
                      key={item.label}
                      href={item.href}
                      className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-300 hover:bg-white/5 hover:text-amber-300 transition-colors"
                    >
                      <item.icon size={16} className="text-amber-300 flex-shrink-0" />
                      <span className="menu-item-text">{item.label}</span>
                    </Link>
                  ))}
                </div>
              </div>
            </>
          )}
        </nav>

        {/* Logout */}
        <div className="p-3 border-t border-white/7">
          <a
            href="/logout"
            className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-400 hover:bg-white/5 hover:text-amber-300 transition-colors"
          >
            <svg className="menu-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
            {!collapsed && <span className="menu-logout-text">Cerrar Sesión</span>}
          </a>
        </div>
      </aside>

      {/* Main content */}
      <main className="ml-[260px] lg:ml-[260px] min-h-screen bg-[#0A0A0A] px-4 lg:px-8 py-8">
        {children}
      </main>

      {/* Chatbot floating button */}
      <button
        id="chatbotToggle"
        className="fixed bottom-6 right-6 z-40 w-12 h-12 rounded-full bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center shadow-lg shadow-amber-500/40 hover:shadow-xl hover:shadow-amber-500/60 hover:scale-105 transition-all"
        title="CineGuru — Tu guía personal de cine"
        aria-label="Abrir CineGuru"
      >
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>
        <span id="chatbotBadge" className="absolute top-1 right-1 w-4 h-4 rounded-full bg-red-500 text-white text-xs font-bold flex items-center justify-center hidden">
          1
        </span>
      </button>

      {/* Chatbot panel */}
      <div id="chatbotPanel" className={`fixed bottom-20 right-6 w-80 h-96 bg-[#0A0A0A] border border-white/7 rounded-2xl shadow-xl shadow-black/50 z-50 flex flex-col ${chatOpen ? "" : "hidden"}`} role="dialog" aria-label="Chatbot de recomendaciones">
        <div id="chatbotHeader" className="flex items-center gap-3 p-4 border-b border-white/7 bg-gradient-to-r from-slate-950 to-slate-900 rounded-t-2xl">
          <div className="cb-avatar w-8 h-8 rounded-full bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
              <circle cx="12" cy="8" r="4" /><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
            </svg>
          </div>
          <div className="cb-info flex-1">
            <div className="cb-name font-bold text-white text-sm">CineGuru</div>
            <div className="cb-status text-slate-400 text-xs">Tu guía personal de cine</div>
          </div>
          <button id="chatbotClose" onClick={() => setChatOpen(false)} className="text-slate-400 hover:text-amber-300" aria-label="Cerrar chatbot">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 6L6 18M6 6l12 12" /></svg>
          </button>
        </div>
        <div id="chatbotMessages" className="flex-1 p-4 overflow-y-auto">
          <div id="chatbotWelcome" className="text-slate-300 text-sm space-y-2">
            <p><strong>¡Hola! Soy CineGuru 🎬</strong></p>
            <p>Tu guía personal de cine. Conozco tu historial, tu watchlist y tus gustos.</p>
            <p>Cuéntame qué te apetece ver hoy y te busco algo del catálogo que te encaje.</p>
          </div>
        </div>
        <div id="chatbotInputArea" className="p-4 border-t border-white/7 bg-gradient-to-t from-[#0A0A0A] to-transparent">
          <div className="flex gap-2">
            <textarea
              id="chatbotInput"
              placeholder="¿Qué tipo de película buscas?"
              rows={1}
              className="flex-1 bg-[#111111] border border-white/7 rounded-lg px-3 py-2 text-white placeholder-slate-500 text-sm resize-none focus:outline-none focus:border-amber-400"
              aria-label="Escribe tu mensaje"
            />
            <button id="chatbotSend" className="w-10 h-10 rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center hover:scale-105 transition-transform" title="Enviar" aria-label="Enviar mensaje">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
                <line x1="22" y1="2" x2="11" y2="13" />
                <polygon points="22 2 15 22 11 13 2 9 22 2" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
