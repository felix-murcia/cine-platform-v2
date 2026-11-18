"use client"

import { useState } from "react"
import { RefreshCw, Download, AlertCircle } from "lucide-react"
import { apiClient } from "@/lib/api"
import styles from './page.module.css'

interface SyncResult {
  processed?: number
  created?: number
  updated?: number
  skipped?: number
  imdb_failures?: number
  errors?: Array<{ file: string; error: string }>
  error?: string
}

export const dynamic = "force-dynamic"

export default function SyncPage() {
  const [isSyncing, setIsSyncing] = useState(false)
  const [syncResult, setSyncResult] = useState<SyncResult | null>(null)

  const handleSync = async () => {
    setIsSyncing(true)
    setSyncResult(null)

    try {
      const result = (await apiClient.post('/admin/sync')) as SyncResult
      setSyncResult(result)
    } catch (error) {
      console.error('Sync failed:', error)
      setSyncResult({ error: 'Sync failed', processed: 0, created: 0, updated: 0, skipped: 0 })
    } finally {
      setIsSyncing(false)
    }
  }

  return (
    <div className={styles.page}>
      {/* Page topbar */}
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Sincronizar</span>
          <h1 className={styles.pageHeading}>Sincronizar Catálogo</h1>
        </div>
      </header>

      {/* Description */}
      <p className={styles.description}>Sincroniza el catálogo con proveedores externos.</p>

      {/* Sync Card */}
      <article className={styles.syncCard}>
        <header className={styles.syncCardHeader}>
          <span className={styles.syncCardIcon} aria-hidden="true">
            <Download size={20} />
          </span>
          <h2 className={styles.syncCardTitle}>Sincronizar Catálogo</h2>
        </header>

        <button
          className={styles.syncButton}
          onClick={handleSync}
          disabled={isSyncing}
        >
          {isSyncing && (
            <RefreshCw className={styles.syncButtonSpinner} size={18} />
          )}
          {isSyncing ? 'Sincronizando...' : 'Iniciar Sincronización'}
        </button>
      </article>

      {/* Result Card */}
      {syncResult && (
        <article className={styles.resultCard}>
          <header className={styles.resultCardHeader}>
            <h3 className={styles.resultCardTitle}>Resultado de Sincronización</h3>
          </header>

          <div className={styles.resultCardContent}>
            {syncResult.error ? (
              <p className={styles.resultError}>
                <AlertCircle size={16} style={{ display: "inline-block", marginRight: "8px", verticalAlign: "middle" }} />
                Error: {syncResult.error}
              </p>
            ) : (
              <>
                <div className={styles.resultGrid}>
                  <div className={styles.resultItem}>
                    <span className={styles.resultItemLabel}>Archivos procesados</span>
                    <span className={styles.resultItemValue}>{syncResult.processed || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultItemLabel}>Nuevas entradas</span>
                    <span className={styles.resultItemValue}>{syncResult.created || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultItemLabel}>Actualizadas</span>
                    <span className={styles.resultItemValue}>{syncResult.updated || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultItemLabel}>Omitidas</span>
                    <span className={styles.resultItemValue}>{syncResult.skipped || 0}</span>
                  </div>
                  <div className={styles.resultItem}>
                    <span className={styles.resultItemLabel}>Fallos IMDB</span>
                    <span className={styles.resultItemValue}>{syncResult.imdb_failures || 0}</span>
                  </div>
                </div>

                {syncResult.errors && syncResult.errors.length > 0 && (
                  <div className={styles.resultErrors}>
                    <p className={styles.resultErrorsTitle}>Errores detectados</p>
                    <ul className={styles.resultErrorsList}>
                      {syncResult.errors.map((err: any, i: number) => (
                        <li key={i}>
                          <strong>{err.file}:</strong> {err.error}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )}
          </div>
        </article>
      )}
    </div>
  )
}