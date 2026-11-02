"use client"
import AdminLayout from "@/components/AdminLayout"
import Link from "next/link"
import { useState } from "react"
import { apiClient } from "@/lib/api"
import { Film } from "lucide-react"

export const dynamic = "force-dynamic"

export default function SyncPage() {
  const [isSyncing, setIsSyncing] = useState(false)
  const [syncResult, setSyncResult] = useState<Record<string, any> | null>(null)

  const handleSync = async () => {
    setIsSyncing(true)
    setSyncResult(null)

    try {
      const result = (await apiClient.post('/api/v1/admin/sync')) as Record<string, any>
      setSyncResult(result)
    } catch (error) {
      console.error('Sync failed:', error)
      setSyncResult({ error: 'Sync failed', processed: 0, created: 0, updated: 0, skipped: 0 })
    } finally {
      setIsSyncing(false)
    }
  }

  return (
    <AdminLayout>
      <div className="space-y-8">
        <div className="page-topbar">
          <div className="page-topbar-left">
            <span className="page-label">Sincronizar</span>
            <h1 className="page-heading">Sincronizar Catálogo</h1>
          </div>
          <div className="page-topbar-right flex items-center gap-4"></div>
        </div>

        <p className="text-slate-400">Sincroniza el catálogo con proveedores externos.</p>

        <button
          onClick={handleSync}
          disabled={isSyncing}
          className={`bg-amber-600 hover:bg-amber-700 disabled:bg-slate-600 text-white px-6 py-3 rounded-lg font-medium transition-colors w-full flex items-center justify-center gap-2 ${isSyncing ? 'animate-pulse' : ''}`}
        >
          {isSyncing && (
            <svg className="w-5 h-5 animate-spin" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          )}
          {isSyncing ? 'Sincronizando...' : 'Iniciar Sincronización'}
        </button>

        {syncResult && (
          <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md mt-6">
            <h3 className="font-bold text-slate-100 mb-3">Resultado de Sincronización</h3>
            {syncResult.error ? (
              <p className="text-red-400">Error: {syncResult.error}</p>
            ) : (
              <div className="text-sm text-slate-400 space-y-2">
                <div className="flex justify-between">
                  <span>Archivos procesados:</span>
                  <span className="text-amber-300">{syncResult.processed || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span>Nuevas entradas:</span>
                  <span className="text-amber-300">{syncResult.created || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span>Omitidas (ya existían):</span>
                  <span className="text-amber-300">{syncResult.skipped || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span>Fallos de OMDB:</span>
                  <span className="text-amber-300">{syncResult.omdb_failures || 0}</span>
                </div>
                {syncResult.errors && syncResult.errors.length > 0 && (
                  <div className="text-xs text-red-400 mt-2">
                    <strong>Errores:</strong>
                    <ul className="list-disc list-inside mt-1">
                      {syncResult.errors.map((err: any, i: number) => (
                        <li key={i}>{err.file}: {err.error}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </AdminLayout>
  )
}