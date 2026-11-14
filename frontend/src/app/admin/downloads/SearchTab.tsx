"use client"

import { useState } from "react"
import { apiClient } from "@/lib/api"
import styles from "./page.module.css"

interface SearchResultItem {
  guid: string
  title: string
  indexer: string
  size: number
  seeders: number
  leechers: number
  magnet_url: string | null
  torrent_url: string | null
}

export function SearchTab() {
  const [query, setQuery] = useState("")
  const [results, setResults] = useState<SearchResultItem[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [downloading, setDownloading] = useState<Set<string>>(new Set())

  const sizeMB = (bytes: number): string =>
    (bytes / 1024 / 1024).toFixed(2) + " MB"

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    const term = query.trim()
    if (!term) return
    setLoading(true)
    setError(null)
    try {
      const data = await apiClient.post<SearchResultItem[]>(
        "/search/torrents",
        { query: term, limit: 20 },
      )
      setResults(Array.isArray(data) ? data : [])
    } catch {
      setError("No se pudieron obtener los resultados de búsqueda.")
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = async (item: SearchResultItem) => {
    const source = item.magnet_url ?? item.torrent_url
    if (!source) return
    setDownloading((prev) => {
      const n = new Set(prev)
      n.add(item.guid)
      return n
    })
    try {
      await apiClient.post(
        `/downloads/torrents?source=${encodeURIComponent(source)}`,
        undefined,
      )
    } finally {
      setDownloading((prev) => {
        const n = new Set(prev)
        n.delete(item.guid)
        return n
      })
    }
  }

  return (
    <section className={styles.searchPanel}>
      <form onSubmit={handleSearch} className={styles.searchInputGroup}>
        <input
          type="text"
          className={styles.searchInput}
          placeholder="Buscar película (ej: The Matrix 1999)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button
          className={styles.searchButton}
          type="submit"
          disabled={loading}
        >
          {loading ? "Buscando…" : "Buscar"}
        </button>
      </form>

      {error && (
        <div className={`${styles.searchStatus} ${styles.searchStatusError}`}>
          {error}
        </div>
      )}

      {results.length > 0 && (
        <div className={styles.resultsSection}>
          <table className={styles.resultsTable}>
            <thead>
              <tr>
                <th>Título</th>
                <th>Indexer</th>
                <th>Seeders</th>
                <th>Leechers</th>
                <th>Tamaño</th>
                <th>Descargar</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r) => (
                <tr key={r.guid}>
                  <td>{r.title}</td>
                  <td>{r.indexer}</td>
                  <td>{r.seeders}</td>
                  <td>{r.leechers}</td>
                  <td>{sizeMB(r.size)}</td>
                  <td>
                    <button
                      className={styles.btnDownload}
                      onClick={() => handleDownload(r)}
                      disabled={
                        downloading.has(r.guid) ||
                        (!r.magnet_url && !r.torrent_url)
                      }
                    >
                      {downloading.has(r.guid) ? "Descargando…" : "Descargar"}
                    </button>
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
