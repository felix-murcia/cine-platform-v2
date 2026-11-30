"use client";

import { useEffect, useState } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { performLogout } from '@/lib/logout'
import { Film, Tv, LogOut, User, ChevronLeft, ChevronRight } from 'lucide-react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  const { user, isLoading, logout: authLogout } = useAuthStore()
  const router = useRouter()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [collapsed, setCollapsed] = useState(true) // Escritorio: colapsado por defecto (solo iconos)

  useEffect(() => {
    const onResize = () => setMobileOpen(false)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  /* En móvil el menú se abre siempre expandido para que los textos se lean */
  const openMenu = () => {
    setCollapsed(false)
    setMobileOpen(true)
  }

  const closeMenu = () => setMobileOpen(false)

  const handleLogout = async () => {
    await performLogout()
    router.replace('/login')
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-a-bg flex items-center justify-center">
        <p className="text-slate-400">Cargando...</p>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-a-bg text-a-text-1 font-inter">
      {/* Barra superior móvil: se va con el scroll (hallazgo 107) */}
      <header className="mobile-topbar">
        <button
          onClick={() => (mobileOpen ? closeMenu() : openMenu())}
          className="menu-toggle"
          aria-label={mobileOpen ? 'Cerrar menú' : 'Abrir menú'}
          aria-expanded={mobileOpen}
          aria-controls="public-side-menu"
        >
          <svg width="20" height="14" viewBox="0 0 20 14" fill="none" aria-hidden="true">
            <line x1="0" y1="1" x2="20" y2="1" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            <line x1="0" y1="7" x2="20" y2="7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            <line x1="0" y1="13" x2="20" y2="13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
        </button>
        <span className="mobile-topbar-brand">
          Cine<span className="text-amber-400">Platform</span>
        </span>
      </header>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          data-testid="menu-overlay"
          onClick={() => setMobileOpen(false)}
          className="menu-overlay active backdrop-blur-sm"
        />
      )}

      {/* Sidebar */}
      <aside
        id="public-side-menu"
        className={`side-menu z-50 shadow-xl shadow-black-50 border-r border-white-7 lg:static ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'open' : ''}`}
        aria-label="Navegación principal"
      >
        {/* Collapse toggle button (desktop only) - always visible on hover of sidebar */}
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="menu-collapse-btn"
          title={collapsed ? 'Expandir menú' : 'Colapsar menú'}
          aria-label={collapsed ? 'Expandir menú' : 'Colapsar menú'}
        >
          {collapsed ? (
            <ChevronRight size={20} className="text-white" />
          ) : (
            <ChevronLeft size={20} className="text-white" />
          )}
        </button>

        {/* Logo */}
        <div className="menu-header flex items-center gap-3 px-4 pb-8 border-b border-white-7">
          <div className="menu-logo-wrapper w-9 h-9 rounded-lg from-amber-500 to-amber-300 flex items-center justify-left shrink-0">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.5" />
              <polygon points="10,8 16,12 10,16" fill="#C9A84C" />
            </svg>
          </div>
          {!collapsed && (
            <h2 className="font-playfair font-black text-xl text-white">
              Cine<span className="text-amber-400">Platform</span>
            </h2>
          )}
        </div>

        {/* User info */}
        {!collapsed && (
          <div className="menu-user px-4 py-4 border-b border-white-7">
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
        <nav className="menu-items flex-1 px-2 py-4 overflow-y-auto" onClick={closeMenu}>
          <div className="menu-section-title text-xs font-bold text-slate-500 uppercase tracking-widest px-3 mb-3">
            PRINCIPAL
          </div>
          <div className="flex flex-col gap-0.5">
            <Link href="/catalog" className="menu-item">
              <Film size={18} className="text-amber-300 flex-shrink-0" />
              <span className="menu-item-text">Películas</span>
            </Link>
            <Link href="/series" className="menu-item">
              <Tv size={18} className="text-amber-300 flex-shrink-0" />
              <span className="menu-item-text">Series</span>
            </Link>
          </div>

          {user && user.role === 'admin' && (
            <>
              <div className="menu-section-title mt-4">
                <div className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">
                  ADMINISTRACIÓN
                </div>
                <div className="flex flex-col gap-0.5">
                  <Link href="/admin/sync" className="menu-item menu-item-secondary">
                    <span className="menu-icon">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-amber-300">
                        <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" />
                        <path d="M21 3v5h-5" />
                        <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" />
                        <path d="M8 16H3v5" />
                      </svg>
                    </span>
                    <span className="menu-item-text">Sincronizar</span>
                  </Link>
                  <Link href="/admin/manage" className="menu-item menu-item-secondary">
                    <span className="menu-icon">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-amber-300">
                        <rect width="7" height="9" x="3" y="3" rx="1" />
                        <rect width="7" height="5" x="14" y="3" rx="1" />
                        <rect width="7" height="9" x="14" y="12" rx="1" />
                        <rect width="7" height="5" x="3" y="16" rx="1" />
                      </svg>
                    </span>
                    <span className="menu-item-text">Panel Admin</span>
                  </Link>
                  <Link href="/admin/optimize" className="menu-item menu-item-secondary">
                    <span className="menu-icon">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-amber-300">
                        <path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z" />
                        <path d="M20 3v4" />
                        <path d="M22 5h-4" />
                        <path d="M4 17v2" />
                        <path d="M5 18H3" />
                      </svg>
                    </span>
                    <span className="menu-item-text">Optimizador</span>
                  </Link>
                  <Link href="/admin/downloads" className="menu-item menu-item-secondary">
                    <span className="menu-icon">
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-amber-300">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                        <polyline points="7 10 12 15 17 10" />
                        <line x1="12" x2="12" y1="15" y2="3" />
                      </svg>
                    </span>
                    <span className="menu-item-text">Descargas</span>
                  </Link>
                </div>
              </div>
            </>
          )}

          {/* Login/Logout at the bottom */}
          <div className="menu-logout-wrapper mt-auto p-3 border-t border-white-7">
            {user ? (
              <button
                onClick={handleLogout}
                className="menu-logout flex items-center gap-3 w-full"
              >
                <LogOut size={18} className="text-amber-300 flex-shrink-0" />
                <span className="menu-logout-text">Cerrar Sesión</span>
              </button>
            ) : (
              <Link href="/login" className="menu-logout flex items-center gap-3 w-full">
                <User size={18} className="text-amber-300 flex-shrink-0" />
                <span className="menu-logout-text">Iniciar Sesión</span>
              </Link>
            )}
          </div>
        </nav>
      </aside>

      {/* Main content */}
      <main className={`main-content ${collapsed ? 'expanded' : ''} min-h-screen bg-[#0A0A0A] px-4 lg:px-8 py-8`}>
        {children}
      </main>
    </div>
  )
}