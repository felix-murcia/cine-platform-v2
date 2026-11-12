"use client";

import { useState } from 'react'
import styles from './login.module.css'

/**
 * Boton de login OAuth2 con estado de carga y error.
 * Es Client Component porque necesita onClick y gestionar estado local.
 * El page (Server Component) solo renderiza este componente sin pasarle
 * handlers.
 */
export function LoginButton() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleClick = async () => {
    setError(null)
    setLoading(true)

    const btnEl = document.getElementById('oauth-login-btn')
    const btn = btnEl as HTMLButtonElement | null
    if (btn) {
      btn.disabled = true
      btn.textContent = 'Redirigiendo a OAuth2...'
    }

    try {
      const res = await fetch('/users/auth/login-url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        cache: 'no-store',
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.error || 'Error al iniciar el flujo de autenticacion')
      }
      const data = await res.json()
      const { authorization_url } = data as { authorization_url?: string }
      if (!authorization_url) {
        throw new Error('authorization_url no recibida')
      }
      window.location.href = authorization_url
    } catch (err) {
      console.error('Error iniciando OAuth2:', err)
      if (btn) {
        btn.disabled = false
        btn.textContent = 'Iniciar sesion'
      }
      setError('Error: ' + (err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <button
        type="button"
        id="oauth-login-btn"
        className={styles.loginOauthBtn}
        disabled={loading}
        onClick={handleClick}
      >
        {loading ? 'Redirigiendo a OAuth2...' : 'Iniciar sesion'}
      </button>

      {error && <p className={styles.loginError}>{error}</p>}

      <p className={styles.loginInfoText}>
        Accede con tu cuenta OAuth2 segura
      </p>
    </>
  )
}
