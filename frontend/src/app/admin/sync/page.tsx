"use client"

import { useEffect, useState } from "react"
import { RefreshCw, Plus, Pencil, Trash2 } from "lucide-react"
import { apiClient } from "@/lib/api"
import { apiErrorDetail } from "@/lib/apiErrorDetail"
import { statusTone } from "@/lib/statusTone"
import styles from './page.module.css'

interface SyncResult {
  processed?: number
  created?: number
  updated?: number
  skipped?: number
  deleted?: number
  imdb_success?: number
  imdb_failures?: number
  errors?: Array<{ file: string; error: string }>
}

type Outcome = { result: SyncResult } | { failure: string }

export const dynamic = "force-dynamic"

const STEPS = [
  { Icon: Plus, text: "Añade los archivos nuevos" },
  { Icon: Pencil, text: "Completa datos y carátulas" },
  { Icon: Trash2, text: "Quita lo que ya no está en disco" },
]

function useElapsed(running: boolean): string {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    if (!running) return
    setSeconds(0)
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [running])
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`
}

function badgeFor(outcome: Outcome) {
  if ("failure" in outcome) return { label: "Error", tone: statusTone("error") }
  if (outcome.result.errors?.length) return { label: "Con errores", tone: statusTone("pending") }
  return { label: "Completado", tone: statusTone("completed") }
}

function ResultSummary({ result }: { result: SyncResult }) {
  const errors = result.errors ?? []
  const figures = [
    { label: "nuevas", value: result.created ?? 0 },
    { label: "quitadas", value: result.deleted ?? 0 },
    { label: "con error", value: errors.length },
  ]
  return (
    <>
      <div className={styles.figures}>
        {figures.map((figure) => (
          <div key={figure.label} className={styles.figure}>
            <span className={styles.figureValue}>{figure.value}</span>
            <span className={styles.figureLabel}>{figure.label}</span>
          </div>
        ))}
      </div>
      <p className={styles.detail}>
        {`${result.processed ?? 0} revisados · ${result.skipped ?? 0} sin cambios · ${result.updated ?? 0} actualizados`}
      </p>
      <p className={styles.detail}>
        {`Datos de IMDb: ${result.imdb_success ?? 0} bien, ${result.imdb_failures ?? 0} fallos`}
      </p>
      {errors.length > 0 && (
        <details className={styles.errors}>
          <summary>Ver errores</summary>
          <ul>
            {errors.map((e, i) => (
              <li key={i}><strong>{e.file}:</strong> {e.error}</li>
            ))}
          </ul>
        </details>
      )}
    </>
  )
}

export default function SyncPage() {
  const [isSyncing, setIsSyncing] = useState(false)
  const [outcome, setOutcome] = useState<Outcome | null>(null)
  const elapsed = useElapsed(isSyncing)

  const handleSync = async () => {
    setIsSyncing(true)
    setOutcome(null)
    try {
      setOutcome({ result: (await apiClient.post('/admin/sync')) as SyncResult })
    } catch (error) {
      console.error('Sync failed:', error)
      setOutcome({ failure: apiErrorDetail(error) ?? "No se pudo completar la sincronización" })
    } finally {
      setIsSyncing(false)
    }
  }

  const badge = outcome && badgeFor(outcome)

  return (
    <div className={styles.page}>
      <h1 className={styles.heading}>Sincronizar catálogo</h1>

      <section className={styles.card}>
        <ul className={styles.steps}>
          {STEPS.map(({ Icon, text }) => (
            <li key={text}><Icon size={18} aria-hidden="true" />{text}</li>
          ))}
        </ul>
        {isSyncing && (
          <p className={styles.progress}>
            Puede tardar varios minutos · <span role="timer">{elapsed}</span>
          </p>
        )}
        <div className={styles.actions}>
          <button className={styles.button} onClick={handleSync} disabled={isSyncing}>
            <RefreshCw size={16} aria-hidden="true" className={isSyncing ? styles.spinner : undefined} />
            {isSyncing ? 'Sincronizando...' : 'Sincronizar'}
          </button>
        </div>
      </section>

      {outcome && badge && (
        <section className={styles.card} aria-live="polite">
          <header className={styles.cardHeader}>
            <h2 className={styles.cardTitle}>Resultado</h2>
            <span className={`${styles.badge} ${badge.tone}`}>{badge.label}</span>
          </header>
          {"failure" in outcome ? <p className={styles.detail}>{outcome.failure}</p> : <ResultSummary result={outcome.result} />}
        </section>
      )}
    </div>
  )
}
