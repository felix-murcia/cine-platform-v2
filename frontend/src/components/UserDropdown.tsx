"use client";

import { useAuthStore } from '@/stores/authStore';
import { apiClient } from '@/lib/api';
import { useRouter } from 'next/navigation';
import { Film, Tv, Settings, Plus, LogOut, User, History } from 'lucide-react';
import Link from 'next/link';

export default function UserDropdown() {
  const { user, logout: logoutStore, isLoading } = useAuthStore();
  const router = useRouter();

  const handleLogout = async () => {
    try {
      const csrfToken = document.cookie.split('; ').find(row => row.startsWith('cine_csrf_token='))?.split('=')[1];
      await apiClient.post('/users/auth/logout', {}, {
        headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {},
      });
    } catch (e) {
      console.error('Logout error:', e);
    } finally {
      logoutStore();
      if (typeof window !== 'undefined') {
        sessionStorage.removeItem('cine_oauth_state');
        sessionStorage.removeItem('cine_pkce_verifier');
        localStorage.removeItem('cine_oauth_state');
        localStorage.removeItem('cine_pkce_verifier');
      }
      router.replace('/login');
    }
  };

  if (isLoading) {
    return (
      <div className="relative group">
        <button className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white-7 bg-[#111111] animate-pulse">
          <div className="w-8 h-8 rounded-full bg-slate-700" />
          <span className="hidden sm:block text-sm font-medium text-white">Cargando...</span>
        </button>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="relative group">
        <Link href="/login" className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white-7 bg-[#111111] hover:bg-[#141414] hover:border-amber-500/50 transition-all">
          <User size={20} className="text-amber-300" />
          <span className="hidden sm:block text-sm font-medium text-white">Iniciar sesión</span>
        </Link>
      </div>
    );
  }

  const displayName = user.username || user.email || 'Usuario';

  return (
    <div className="relative group">
      <button className="flex items-center gap-2 px-3 py-2 rounded-lg border border-white-7 bg-[#111111] hover:bg-[#141414] hover:border-amber-500/50 transition-all">
        {user.avatar_url ? (
          <img src={user.avatar_url} alt="Perfil" className="w-8 h-8 rounded-full object-cover border border-white-7" />
        ) : (
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-amber-500 to-amber-300 flex items-center justify-center">
            <User size={16} className="text-slate-950" />
          </div>
        )}
        <span className="hidden sm:block text-sm font-medium text-white">{displayName}</span>
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-slate-400">
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      <div className="absolute right-0 mt-2 w-56 bg-[#111111] border border-white-7 rounded-lg shadow-xl shadow-black-60 hidden group-hover:block z-50">
        <div className="px-4 py-3 border-b border-white-7">
          <div className="flex flex-col gap-1">
            <strong className="text-white text-sm">{displayName}</strong>
            <span className="text-slate-500 text-xs">{user.email}</span>
          </div>
        </div>
        <div className="border-y border-white-7">
          <Link href="/profile" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
            <User size={15} className="text-amber-300" />
            Mi Perfil
          </Link>
          <Link href="/settings" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
            <Settings size={15} className="text-amber-300" />
            Configuración
          </Link>
          <Link href="/history" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
            <History size={15} className="text-amber-300" />
            Mi Watchlist
          </Link>
          <Link href="/propose" className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors">
            <Plus size={15} className="text-amber-300" />
            Proponer película / serie
          </Link>
          <div className="border-t border-white-7"></div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-4 py-3 text-sm text-slate-300 hover:bg-[#141414] hover:text-white transition-colors text-left"
          >
            <LogOut size={15} className="text-amber-300" />
            Cerrar Sesión
          </button>
        </div>
      </div>
    </div>
  );
}