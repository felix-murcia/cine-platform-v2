"use client"

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import { ProfileCard } from '@/components/ProfileCard'
import styles from './page.module.css'

export const dynamic = 'force-dynamic'

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
  last_login?: string | null
  created_at?: string | null
}

export default function ProfilePage() {
  const { user, isLoading, logout } = useAuthStore()
  const router = useRouter()

  // Mientras se resuelve la sesion, mostramos skeleton en lugar de
  // "Inicia sesion" -> flash evitable tras un F5.
  if (isLoading) {
    return (
      <div className={styles.state}>
        <p className="text-cine-secondary-70 animate-pulse">Cargando perfil...</p>
      </div>
    )
  }

  if (!user) {
    return (
      <div className={styles.state}>
        <p className={styles.statePrimary}>Inicia sesión para ver tu perfil</p>
        <Link href="/login" className={styles.stateLink}>
          Iniciar sesión
        </Link>
      </div>
    )
  }

  const handleLogout = async () => {
    try {
      const csrfToken = document.cookie.split('; ').find(row => row.startsWith('cine_csrf_token='))?.split('=')[1]
      await apiClient.post('/users/auth/logout', {}, {
        headers: csrfToken ? { 'X-CSRF-Token': csrfToken } : {},
      })
    } catch {
      // Si la peticion falla, igual limpiamos el store localmente.
    }
    logout()
    router.push('/login')
  }

  return (
    <div className={styles.page}>
      <header className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Cuenta</span>
          <h1 className="page-heading">Mi Perfil</h1>
        </div>
        <div className="page-topbar-right">
          <Link href="/" className={styles.secondaryButton}>
            Volver al inicio
          </Link>
        </div>
      </header>

      <ProfileCard user={user as User} />

      <div className={styles.actions}>
        <button type="button" onClick={handleLogout} className={styles.dangerButton}>
          Cerrar sesión
        </button>
      </div>
    </div>
  )
}
