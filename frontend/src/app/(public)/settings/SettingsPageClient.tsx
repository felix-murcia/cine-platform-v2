"use client"

import { useEffect, useState } from 'react'
import Link from 'next/link'
import styles from './page.module.css'

interface User {
  id: string
  email: string
  username: string
  role: string
}

const PREF_KEY = 'cine_only_spanish'

export default function SettingsPageClient({ user }: { user: User }) {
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
    window.location.href = '/logout'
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
        <form action="/logout" method="POST">
          <button type="submit" className="dangerButton">
            Cerrar sesión
          </button>
        </form>
      </div>
    </div>
  )
}