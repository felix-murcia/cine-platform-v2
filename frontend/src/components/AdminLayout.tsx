"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";
import { Film, Tv, Sparkles, Download, RefreshCw, LayoutDashboard } from "lucide-react";
import { useAuthStore } from '@/stores/authStore';

const adminNav = [
  { label: "Películas", href: "/catalog", icon: Film, tab: "movies" },
  { label: "Series", href: "/series", icon: Tv, tab: "series" },
];

const adminItems = [
  { label: "Catálogo", href: "/admin/catalog", icon: Film },
  { label: "Sincronizar", href: "/admin/sync", icon: RefreshCw },
  { label: "Panel Admin", href: "/admin/manage", icon: LayoutDashboard },
  { label: "Optimizador", href: "/admin/optimize", icon: Sparkles },
  { label: "Descargas", href: "/admin/downloads", icon: Download },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const router = useRouter();
  const pathname = usePathname();
  const { user } = useAuthStore();

  useEffect(() => {
    const handleResize = () => setMobileOpen(false);
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  const navToTab = (tab: string) => {
    if (tab === "movies") router.push("/catalog");
    else if (tab === "series") router.push("/series");
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-amber-950 text-slate-100 flex font-inter">
      {/* Mobile hamburger */}
      <button 
        onClick={() => setMobileOpen(!mobileOpen)} 
        className="lg:hidden fixed top-4 left-4 z-50 bg-amber-600 hover:bg-amber-500 text-white p-2 rounded-lg shadow-lg shadow-amber-900-40"
        aria-label={mobileOpen ? "Cerrar menú" : "Abrir menú"}
      >
        <svg width="20" height="14" viewBox="0 0 20 14" fill="none" aria-hidden="true">
          <line x1="0" y1="1" x2="20" y2="1" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
          <line x1="0" y1="7" x2="20" y2="7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
          <line x1="0" y1="13" x2="20" y2="13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
        </svg>
      </button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div 
          onClick={() => setMobileOpen(false)} 
          className="fixed inset-0 bg-black-60 z-40 lg:hidden backdrop-blur-sm"
        />
      )}

      {/* Sidebar */}
      <aside 
        className={`${collapsed ? "w-20" : "w-72"} ${mobileOpen ? "translate-x-0" : "-translate-x-full"} fixed top-0 left-0 h-full bg-gradient-to-b from-slate-950 to-slate-900 border-r border-amber-900-30 z-50 flex flex-col transition-all duration-300 lg:translate-x-0 shadow-2xl shadow-black-50`}
      >
        {/* Collapse button */}
        <div className="relative">
          <button 
            onClick={() => setCollapsed(!collapsed)} 
            className="menu-collapse-btn absolute right-2 top-4 lg:hidden"
            title={collapsed ? "Expandir menú" : "Colapsar menú"}
            role="button"
          >
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <path d={collapsed ? "M9 18l6-6-6-6" : "M15 18l-6-6 6-6"} />
            </svg>
          </button>
        </div>

        {/* Logo */}
        <div className="menu-header h-16 flex items-center gap-3 px-4 border-b border-amber-900-20 bg-gradient-to-r from-slate-900 to-slate-950">
          <div className="menu-logo w-9 h-9 rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center shrink-0 shadow-md shadow-amber-500-30">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.5"/>
              <polygon points="10,8 16,12 10,16" fill="#C9A84C"/>
            </svg>
          </div>
          {!collapsed && (
            <h2 className="font-playfair font-black text-xl tracking-tighter text-amber-100">
              Cine<span className="text-amber-400">V2</span>
            </h2>
          )}
        </div>

        {/* User info */}
        {!collapsed && (
          <div className="menu-user px-4 py-4 border-b border-amber-900-20">
            {user ? (
              <>
                <div className="menu-user-email text-sm font-medium text-amber-200">{user.email}</div>
                <div className="menu-user-role text-xs text-slate-400 uppercase tracking-wide">
                  {user.role === 'admin' ? 'Administrador' : 'Usuario'}
                </div>
              </>
            ) : (
              <div className="text-sm text-slate-500">Invitado</div>
            )}
          </div>
        )}

        {/* Nav items */}
        <nav className="flex-1 px-2 py-4 overflow-y-auto">
          {!collapsed && (
            <>
              <div className="menu-section-title text-xs font-bold text-slate-500 uppercase tracking-widest px-3 mb-3">PRINCIPAL</div>
              <div className="flex flex-col gap-0.5">
                {adminNav.map(n => (
                  <Link 
                    key={n.tab} 
                    href={n.href} 
                    onClick={(e) => { e.preventDefault(); navToTab(n.tab); }}
                    className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-300 hover:bg-amber-900-20 hover:text-amber-200 hover:shadow-[inset_0_0_10px_0_rgba(245,158,11,0.15)] transition-all"
                    role="tab"
                    aria-selected={pathname.startsWith(n.href) || pathname.startsWith(n.tab)}
                  >
                    <n.icon size={18} className="text-amber-300 flex-shrink-0" />
                    <span className="menu-item-text">{n.label}</span>
                  </Link>
                ))}
              </div>

              <div className="menu-section-title mt-4">
                <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">ADMINISTRACIÓN</div>
                <div className="flex flex-col gap-0.5">
                  {adminItems.map(item => (
                    <Link 
                      key={item.label} 
                      href={item.href}
                      className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-300 hover:bg-amber-900-20 hover:text-amber-200 transition-colors"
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
        <div className="p-3 border-t border-amber-900-20">
          <a href="/logout" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-400 hover:bg-amber-900-20 hover:text-amber-200 transition-colors">
            <svg className="menu-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>
              <polyline points="16 17 21 12 16 7"/>
              <line x1="21" y1="12" x2="9" y2="12"/>
            </svg>
            {!collapsed && <span className="menu-logout-text">Cerrar Sesión</span>}
          </a>
        </div>
      </aside>

      {/* Mobile sidebar overlay */}
      {mobileOpen && (
        <aside className="fixed top-0 left-0 w-72 h-full bg-gradient-to-b from-slate-950 to-slate-900 border-r border-amber-900-30 z-50 flex flex-col transition-transform lg:hidden shadow-2xl">
          <div className="h-16 flex items-center gap-3 px-4 border-b border-amber-900-20 bg-gradient-to-r from-slate-900 to-slate-950">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.5"/>
                <polygon points="10,8 16,12 10,16" fill="#C9A84C"/>
              </svg>
            </div>
            <span className="font-black text-xl tracking-tighter text-amber-100">Cine<span className="text-amber-400">V2</span></span>
          </div>
          <nav className="flex-1 px-2 py-4 overflow-y-auto">
            <div className="text-xs font-bold text-slate-500 uppercase tracking-widest px-3 mb-3">PRINCIPAL</div>
            <div className="flex flex-col gap-0.5">
              {adminNav.map(n => (
                <Link 
                  key={n.tab} 
                  href={n.href} 
                  onClick={(e) => { e.preventDefault(); navToTab(n.tab); setMobileOpen(false); }}
                  className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-300 hover:bg-amber-900-20"
                >
                  <n.icon size={18} className="text-amber-300" />
                  <span>{n.label}</span>
                </Link>
              ))}
            </div>
            <div className="mt-4">
              <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">ADMINISTRACIÓN</div>
              <div className="flex flex-col gap-0.5">
                {adminItems.map(item => (
                  <Link 
                    key={item.label} 
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-300 hover:bg-amber-900-20"
                  >
                    <item.icon size={16} className="text-amber-300" />
                    <span>{item.label}</span>
                  </Link>
                ))}
              </div>
            </div>
          </nav>
        </aside>
      )}

      {/* Main content */}
      <main className="flex-1 min-w-0 flex flex-col lg:ml-72">
        <header className="h-16 flex items-center justify-between px-6 lg:px-8 border-b border-amber-900-20 bg-gradient-to-r from-slate-950-80 to-slate-900-60 backdrop-blur-md sticky top-0 z-30 shadow-md shadow-black-20">
          <button 
            onClick={() => setCollapsed(!collapsed)} 
            className="lg:hidden text-amber-300 hover:text-amber-200 p-1 rounded-md hover:bg-amber-900-20 transition-colors"
            aria-label="Toggle sidebar"
          >
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <path d={collapsed ? "M9 18l6-6-6-6" : "M15 18l-6-6 6-6"} />
            </svg>
          </button>
          
          <div className="flex items-center gap-4">
            <h1 className="text-xl font-playfair font-black text-amber-100 tracking-tighter hidden md:block">
              Cine <span className="text-amber-400">V2</span>
            </h1>
            <div className="flex gap-2 text-sm text-slate-400">
              <span>Admin</span>
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 self-center" />
            </div>
          </div>
        </header>

        <div className="flex-1 px-4 lg:px-8 py-8 max-w-7xl mx-auto w-full">
          {children}
        </div>
      </main>

      {/* Chatbot floating button - matching legacy */}
      <button 
        id="chatbotToggle" 
        className="fixed bottom-6 right-6 z-40 w-12 h-12 rounded-full bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center shadow-lg shadow-amber-500-40 hover:shadow-xl hover:shadow-amber-500/60 hover:scale-105 transition-all"
        title="CineGuru — Tu guía personal de cine"
        aria-label="Abrir CineGuru"
      >
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        </svg>
        <span id="chatbotBadge" className="absolute top-1 right-1 w-4 h-4 rounded-full bg-red-500 text-white text-xs font-bold flex items-center justify-center hidden">1</span>
      </button>

      {/* Chatbot panel - matching legacy */}
      <div id="chatbotPanel" className="fixed bottom-20 right-6 w-80 h-96 bg-slate-900 border border-amber-900-30 rounded-2xl shadow-2xl shadow-black-50 hidden z-50 flex flex-col" role="dialog" aria-label="Chatbot de recomendaciones">
        <div id="chatbotHeader" className="flex items-center gap-3 p-4 border-b border-amber-900-20 bg-gradient-to-r from-slate-950 to-slate-900 rounded-t-2xl">
          <div className="cb-avatar w-8 h-8 rounded-full bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
              <circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>
            </svg>
          </div>
          <div className="cb-info flex-1">
            <div className="cb-name font-bold text-amber-100 text-sm">CineGuru</div>
            <div className="cb-status text-slate-400 text-xs">Tu guía personal de cine</div>
          </div>
          <button id="chatbotClose" className="text-slate-400 hover:text-amber-300" aria-label="Cerrar chatbot">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 6L6 18M6 6l12 12"/></svg>
          </button>
        </div>
        <div id="chatbotMessages" className="flex-1 p-4 overflow-y-auto">
          <div id="chatbotWelcome" className="text-slate-300 text-sm space-y-2">
            <p><strong>¡Hola! Soy CineGuru 🎬</strong></p>
            <p>Tu guía personal de cine. Conozco tu historial, tu watchlist y tus gustos.</p>
            <p>Cuéntame qué te apetece ver hoy y te busco algo del catálogo que te encaje.</p>
          </div>
        </div>
        <div id="chatbotInputArea" className="p-4 border-t border-amber-900-20 bg-gradient-to-t from-slate-950 to-transparent">
          <div className="flex gap-2">
            <textarea 
              id="chatbotInput" 
              placeholder="¿Qué tipo de película buscas?" 
              rows={1} 
              className="flex-1 bg-slate-800 border border-amber-900-30 rounded-lg px-3 py-2 text-slate-100 placeholder-slate-500 text-sm resize-none focus:outline-none focus:border-amber-400"
              aria-label="Escribe tu mensaje"
            />
            <button id="chatbotSend" className="w-10 h-10 rounded-lg bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center hover:scale-105 transition-transform" title="Enviar" aria-label="Enviar mensaje">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="text-slate-950">
                <line x1="22" y1="2" x2="11" y2="13"/>
                <polygon points="22 2 15 22 11 13 2 9 22 2"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}