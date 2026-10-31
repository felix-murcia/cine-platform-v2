"use client"

import Link from 'next/link'
import { useAuthStore } from '@/stores/authStore'

export function NavMenu() {
  const { isAuthenticated, isLoading, user, logout } = useAuthStore()

  // Mientras se resuelve la sesion, no mostramos ni "Iniciar sesion" ni
  // "Perfil": evitamos el flash de estado incorrecto tras un F5.
  if (isLoading) {
    return (
      <nav className="bg-cine-secondary-5 border-b border-cine-secondary-20 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <span className="text-xl font-bold text-cine-secondary tracking-tighter">
                CINE
              </span>
              <span className="text-sm font-semibold text-cine-accent">V2</span>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-xs text-cine-secondary-70 animate-pulse">
                Cargando sesion…
              </span>
            </div>
          </div>
        </div>
      </nav>
    )
  }

  return (
    <nav className="bg-cine-secondary-5 border-b border-cine-secondary-20 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center gap-2">
            <span className="text-xl font-bold text-cine-secondary tracking-tighter">
              CINE
            </span>
            <span className="text-sm font-semibold text-cine-accent">V2</span>
          </div>

          <div className="hidden md:flex items-center gap-8 text-sm font-medium">
            <Link
              href="/catalog"
              className={`px-3 py-2 rounded-md transition ${
                typeof window !== 'undefined' && window.location.pathname === '/catalog'
                  ? 'bg-cine-accent text-white'
                  : 'text-cine-secondary-70 hover:text-cine-accent'
              }`}
            >
              Películas
            </Link>
            <Link
              href="/series"
              className={`px-3 py-2 rounded-md transition ${
                typeof window !== 'undefined' && window.location.pathname === '/series'
                  ? 'bg-cine-accent text-white'
                  : 'text-cine-secondary-70 hover:text-cine-accent'
              }`}
            >
              Series
            </Link>
            <Link
              href="/search"
              className={`px-3 py-2 rounded-md transition ${
                typeof window !== 'undefined' && window.location.pathname === '/search'
                  ? 'bg-cine-accent text-white'
                  : 'text-cine-secondary-70 hover:text-cine-accent'
              }`}
            >
              Buscar
            </Link>
            <Link
              href="/history"
              className={`px-3 py-2 rounded-md transition ${
                typeof window !== 'undefined' && window.location.pathname === '/history'
                  ? 'bg-cine-accent text-white'
                  : 'text-cine-secondary-70 hover:text-cine-accent'
              }`}
            >
              Historial
            </Link>
            <Link
              href="/continue-watching"
              className={`px-3 py-2 rounded-md transition ${
                typeof window !== 'undefined' && window.location.pathname === '/continue-watching'
                  ? 'bg-cine-accent text-white'
                  : 'text-cine-secondary-70 hover:text-cine-accent'
              }`}
            >
              Continuar viendo
            </Link>
            <div className="relative">
              <button
                className="flex items-center gap-1 px-3 py-2 rounded-md transition text-cine-secondary-70 hover:bg-cine-secondary-10"
              >
                Administración <svg className="w-4 h-4 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7"></path></svg>
              </button>
              <div className="absolute right-0 mt-2 w-48 bg-cine-secondary border border-cine-secondary-20 rounded-lg shadow-lg py-2 z-50">
                <Link href="/admin/catalog" className="block px-4 py-2 text-sm text-cine-secondary-70 hover:bg-cine-secondary-10 hover:text-cine-accent">
                  Catálogo
                </Link>
                <Link href="/admin/sync" className="block px-4 py-2 text-sm text-cine-secondary-70 hover:bg-cine-secondary-10 hover:text-cine-accent">
                  Sincronizar
                </Link>
                <Link href="/admin" className="block px-4 py-2 text-sm text-cine-secondary-70 hover:bg-cine-secondary-10 hover:text-cine-accent">
                  Panel Admin
                </Link>
                <Link href="/admin/optimize" className="block px-4 py-2 text-sm text-cine-secondary-70 hover:bg-cine-secondary-10 hover:text-cine-accent">
                  Optimizador
                </Link>
                <Link href="/admin/downloads" className="block px-4 py-2 text-sm text-cine-secondary-70 hover:bg-cine-secondary-10 hover:text-cine-accent">
                  Descargas
                </Link>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-4">
            {isAuthenticated ? (
              <div className="flex items-center gap-3">
                <Link href="/profile" className="text-xs text-cine-secondary-70 hover:text-cine-accent hidden sm:inline">
                  Perfil
                </Link>
                <span className="text-xs text-cine-secondary-70 hidden sm:inline">
                  {user?.username || user?.email || 'Usuario'}
                </span>
                <button
                  onClick={logout}
                  className="text-xs text-cine-accent hover:underline font-medium"
                >
                  Cerrar sesión
                </button>
              </div>
            ) : (
              <Link href="/login" className="bg-cine-accent text-white px-4 py-2 rounded-md text-sm font-medium hover:opacity-90 transition">
                Iniciar sesión
              </Link>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}
