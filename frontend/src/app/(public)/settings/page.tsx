"use client"

import { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/stores/authStore'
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

const PREF_KEY = 'cine_only_spanish'

export default function SettingsPage() {
  const { user, logout } = useAuthStore()
  const router = useRouter()
  const [onlySpanish, setOnlySpanish] = useState(
    localStorage.getItem(PREF_KEY) === '1'
  )

  useEffect(() => {
    setOnlySpanish(localStorage.getItem(PREF_KEY) === '1')
  }, [])

  const toggleOnlySpanish = () => {
    const next = !onlySpanish
    setOnlySpanish(next)
    if (next) {
      localStorage.setItem(PREF_KEY, '1')
    } else {
      localStorage.removeItem(PREF_KEY)
    }
  }

  const handleLogout = () => {
    logout()
    router.push('/login')
  }

  if (!user) {
    return (
      <div className="page">
        <header className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Configuración</span>
            <h1 className="page-heading">Configuración</h1>
          </div>
        </header>
        <div className="card">
          <section className="section">
            <h3 className="sectionTitle">Sesión</h3>
            <p>Inicia sesión para configurar tus preferencias.</p>
          </section>
        </div>
        <div className="actions">
          <Link href="/" className="secondaryButton">
            Volver al inicio
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className={styles.page}>
      <header className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Cuenta</span>
          <h1 className="page-heading">Configuración</h1>
        </div>
        <div className="page-topbar-right">
          <Link href="/" className="secondaryButton">
            Volver al inicio
          </Link>
        </div>
      </header>

      <div className={styles.card}>
        <section className={styles.section}>
          <h2 className={styles.sectionTitle}>Idioma</h2>
          <div className={styles.settingRow}>
            <div className={styles.settingText}>
              <h3 className={styles.settingLabel}>Solo en español</h3>
              <p className={styles.settingDescription}>
                Muestra solo películas y series disponibles en español.
              </p>
            </div>
            <label className={styles.switch}>
              <input
                type="checkbox"
                role="switch"
                checked={onlySpanish}
                onChange={toggleOnlySpanish}
                aria-label="Solo en español"
                tabIndex={0}
              />
              <span className={styles.switchTrack} aria-hidden="true" />
            </label>
          </div>
        </section>
      </div>

      <div className="actions">
        <button type="button" onClick={handleLogout} className="dangerButton">
          Cerrar sesión
        </button>
      </div>
    </div>
  )
}
