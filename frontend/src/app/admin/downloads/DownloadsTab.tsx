"use client"

import { useQuery } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import styles from "./page.module.css"

interface TorrentItem {
  id: number
  name: string
  status: string
  progress: number
  rate_download: number
  seeders: number
}

const statusLabel = (s: string): string => {
  switch (s) {
    case "downloading": return "Descargando"
    case "completed": return "Completado"
    case "seeding": return "Compartiendo"
    case "pending": return "Pendiente"
    case "failed": return "Fallido"
    default: return s
  }
}

const speedStr = (bps: number): string => {
  if (bps < 1024) return bps + " B/s"
  if (bps < 1024 * 1024) return (bps / 1024).toFixed(1) + " KB/s"
  return (bps / 1024 / 1024).toFixed(1) + " MB/s"
}

export function DownloadsTab() {
  const { data: torrents = [], isLoading, error } = useQuery({
    queryKey: ["downloads"],
    queryFn: async () => {
      const data = await apiClient.get<TorrentItem[]>(
        "/downloads/torrents?status=all",
      )
      return Array.isArray(data) ? data : []
    },
    retry: false,
    refetchInterval: 5000,
  })

  const handleStop = (id: number) =>
    apiClient.post(`/downloads/torrents/${id}/stop`)
  const handleStart = (id: number) =>
    apiClient.post(`/downloads/torrents/${id}/start`)
  const handleRemove = (id: number) =>
    apiClient.delete(`/downloads/torrents/${id}`)

  return (
    <section className={styles.downloadsList}>
      <div className={styles.dlSectionHeader}>
        <h2 className={styles.cardHeaderTitle}>Descargas Activas</h2>
      </div>

      {isLoading && (
        <div className={styles.dlEmptyState}>
          <p>Cargando descargas…</p>
        </div>
      )}

      {error && (
        <div className={styles.dlEmptyState}>
          <p>Error cargando descargas.</p>
        </div>
      )}

      {torrents.length === 0 && !isLoading && !error && (
        <div className={styles.dlEmptyState}>
          <p>No hay descargas activas.</p>
        </div>
      )}

      {torrents.length > 0 && (
        <table className={styles.downloadsTable}>
          <thead>
            <tr>
              <th>Nombre</th>
              <th>Estado</th>
              <th>Progreso</th>
              <th>Velocidad</th>
              <th>Seeders</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {torrents.map((t) => (
              <tr key={t.id}>
                <td>{t.name}</td>
                <td>{statusLabel(t.status)}</td>
                <td>
                  <div className={styles.dlProgressContainer}>
                    <div
                      className={styles.dlProgressBar}
                      style={{ width: `${Math.min(100, Math.max(0, t.progress))}%` }}
                    />
                  </div>
                  {t.progress}%
                </td>
                <td>{speedStr(t.rate_download)}</td>
                <td>{t.seeders}</td>
                <td className={styles.dlActions}>
                  <button
                    className={styles.dlBtnAction}
                    onClick={() => handleStop(t.id)}
                  >
                    Detener
                  </button>
                  <button
                    className={styles.dlBtnAction}
                    onClick={() => handleStart(t.id)}
                  >
                    Iniciar
                  </button>
                  <button
                    className={`${styles.dlBtnAction} ${styles.dlBtnCancel}`}
                    onClick={() => handleRemove(t.id)}
                  >
                    Eliminar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
