"use client"

import { useEffect, useState } from 'react'
import { apiClient } from '@/lib/api'

interface Proposal {
  id: string
  titulo: string
  estado: string
  notas_admin: string | null
  created_at: string
}

const STATUS_COLOR: Record<string, string> = {
  pendiente: '#888',
  revisada: '#e8a030',
  añadida: '#4caf7d',
  rechazada: '#e55',
}

const CLOSED = ['añadida', 'rechazada']

/** Propuestas del usuario; `version` cambia cuando hay que volver a cargarlas. */
export default function MyProposals({ version }: { version: number }) {
  const [items, setItems] = useState<Proposal[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    apiClient
      .get<{ items: Proposal[] }>('/proposals')
      .then(data => setItems(data.items))
      .catch(() => setError('No se pudieron cargar tus propuestas'))
  }, [version])

  const remove = async (proposal: Proposal) => {
    if (!window.confirm(`¿Eliminar «${proposal.titulo}»?`)) return
    try {
      await apiClient.delete(`/proposals/${proposal.id}`)
      setItems(prev => prev.filter(p => p.id !== proposal.id))
    } catch {
      setError('No se pudo eliminar la propuesta')
    }
  }

  return (
    <section className="section">
      <h2 className="sectionTitle">Mis propuestas</h2>
      {error && (
        <div role="alert" className="error-alert">
          {error}
        </div>
      )}
      {items.length === 0 ? (
        <p>Aún no has propuesto nada.</p>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Título</th>
                <th>Fecha</th>
                <th>Estado</th>
                <th aria-label="Acciones" />
              </tr>
            </thead>
            <tbody>
              {items.map(p => (
                <tr key={p.id}>
                  <td>{p.titulo}</td>
                  <td>{p.created_at.slice(0, 10)}</td>
                  <td>
                    <span
                      title={p.notas_admin ?? undefined}
                      style={{ color: STATUS_COLOR[p.estado] }}
                    >
                      {p.estado}
                    </span>
                  </td>
                  <td>
                    {CLOSED.includes(p.estado) && (
                      <button
                        type="button"
                        aria-label={`Eliminar ${p.titulo}`}
                        onClick={() => remove(p)}
                      >
                        ✕
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
