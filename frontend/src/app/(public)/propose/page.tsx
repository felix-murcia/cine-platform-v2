"use client"

import { useAuthStore } from '@/stores/authStore'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { apiClient } from '@/lib/api'
import MyProposals from './MyProposals'
import styles from './page.module.css'

export const dynamic = 'force-dynamic'

export default function ProposePage() {
  const { user, isLoading: isAuthLoading, logout } = useAuthStore()
  const router = useRouter()
  const [titulosInput, setTitulosInput] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [enviadas, setEnviadas] = useState(0)

  const handleLogout = () => {
    logout()
    router.push('/login')
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    const titulos = titulosInput
      .split('\n')
      .map(t => t.trim())
      .filter(t => t.length > 0)

    if (titulos.length === 0) {
      setError('Al menos un título es requerido')
      return
    }

    setEnviando(true)
    try {
      await apiClient.post('/proposals', { titulos })
      setTitulosInput('')
      setEnviadas(n => n + 1)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Error al enviar la propuesta'
      )
    } finally {
      setEnviando(false)
    }
  }

  if (isAuthLoading) {
    return (
      <div className={styles.state}>
        <p className="text-cine-secondary-70">Cargando sesión...</p>
      </div>
    )
  }

  if (!user) {
    return (
      <div className={styles.state}>
        <p className={styles.statePrimary}>
          Inicia sesión para proponer una película o serie
        </p>
        <a href="/login" className={styles.stateLink}>
          Iniciar sesión
        </a>
      </div>
    )
  }

  return (
    <div className="page" style={{ maxWidth: 960, margin: '0 auto', padding: '32px 24px 64px' }}>
      <header className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Cuenta</span>
          <h1 className="page-heading">Proponer una película / serie</h1>
        </div>
        <div className="page-topbar-right">
          <a href="/" className="secondaryButton">
            Volver al inicio
          </a>
        </div>
      </header>

      <div className="card">
        <section className="section">
          <h2 className="sectionTitle">Detalles de la propuesta</h2>
          {error && (
            <div
              role="alert"
              className="error-alert"
              style={{ color: '#ef4444', fontSize: '0.875rem', marginBottom: '12px' }}
            >
              {error}
            </div>
          )}
          {enviadas > 0 && <p role="status">¡Propuesta enviada! Gracias.</p>}
          <form onSubmit={handleSubmit}>
            <div className="space-y-3">
              <label htmlFor="propose-titles" className="block text-sm font-medium">
                Títulos (uno por línea)
              </label>
              <textarea
                id="propose-titles"
                value={titulosInput}
                onChange={e => setTitulosInput(e.target.value)}
                placeholder="Escribe un título por línea"
                className={`${styles.textarea} w-full h-40 p-3 rounded-lg border border-white-7 bg-[#111] text-white resize-none`}
              />
            </div>
            <div className="actions">
              <button
                type="submit"
                disabled={enviando}
                className="dangerButton"
              >
                {enviando ? 'Enviando...' : 'Enviar propuesta(s)'}
              </button>
            </div>
          </form>
        </section>
        <MyProposals version={enviadas} />
      </div>
    </div>
  )
}
