"use client";

import { useEffect, useRef, useState } from 'react';
import { useAuthStore } from '@/stores/authStore';
import { apiClient } from '@/lib/api';
import { useRouter } from 'next/navigation';
import { Settings, Plus, LogOut, User, History } from 'lucide-react';
import Link from 'next/link';

export default function UserDropdown() {
  const { user, logout: logoutStore, isLoading } = useAuthStore();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;

    const onPointerDown = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };

    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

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
      <div className="profile-dropdown">
        <button className="profile-button" type="button" disabled>
          <img src="/images/default.avif" alt="" className="profile-avatar" />
          <span className="profile-name">Cargando...</span>
        </button>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="profile-dropdown">
        <Link href="/login" className="profile-button">
          <img src="/images/default.avif" alt="" className="profile-avatar" />
          <span className="profile-name">Iniciar sesión</span>
        </Link>
      </div>
    );
  }

  const displayName = user.username || user.email || 'Usuario';

  return (
    <div className="profile-dropdown" ref={containerRef}>
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-haspopup="menu"
        aria-controls="user-menu"
        className="profile-button"
      >
        <img
          src={user.avatar_url || '/images/default.avif'}
          alt="Perfil"
          className="profile-avatar"
        />
        <span className="profile-name">{displayName}</span>
        <svg
          width="12"
          height="12"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          className="profile-arrow-icon"
          aria-hidden="true"
        >
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>

      <div
        id="user-menu"
        role="menu"
        className={`dropdown-menu ${open ? 'show' : ''}`}
        onClick={() => setOpen(false)}
      >
        <div className="dropdown-header">
          <strong>{displayName}</strong>
          <span className="dropdown-email">{user.email}</span>
        </div>

        <div className="dropdown-divider"></div>

        <Link role="menuitem" href="/profile" className="dropdown-item">
          <User size={15} className="dropdown-icon" />
          Mi Perfil
        </Link>
        <Link role="menuitem" href="/settings" className="dropdown-item">
          <Settings size={15} className="dropdown-icon" />
          Configuración
        </Link>
        <Link role="menuitem" href="/history" className="dropdown-item">
          <History size={15} className="dropdown-icon" />
          Mi Watchlist
        </Link>
        <Link role="menuitem" href="/propose" className="dropdown-item">
          <Plus size={15} className="dropdown-icon" />
          Proponer película / serie
        </Link>

        <div className="dropdown-divider"></div>

        <button role="menuitem" onClick={handleLogout} className="dropdown-item logout">
          <LogOut size={15} className="dropdown-icon" />
          Cerrar Sesión
        </button>
      </div>
    </div>
  );
}
