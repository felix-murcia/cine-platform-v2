"use client";

import { useState } from "react";
import { apiClient } from "@/lib/api";
import styles from "./page.module.css";

interface SearchResultItem {
  guid: string;
  title: string;
  indexer: string;
  size: number;
  seeders: number;
  leechers: number;
  magnet_url: string | null;
  torrent_url: string | null;
}

type SearchMode = "search" | "url" | "upload";

/**
 * Extrae el detalle del backend del mensaje de `apiClient`
 * (`API error <status>: <body>`) para no ocultar una caída de indexadores
 * detrás de un mensaje genérico.
 */
function describeSearchError(err: unknown): string {
  const fallback = "No se pudieron obtener los resultados de búsqueda.";
  if (!(err instanceof Error)) {
    return fallback;
  }
  const bodyMatch = /^API error \d+: ([\s\S]*)$/.exec(err.message);
  if (!bodyMatch) {
    return fallback;
  }
  try {
    const body = JSON.parse(bodyMatch[1]) as { detail?: unknown };
    if (typeof body.detail === "string" && body.detail.trim()) {
      return `${fallback.slice(0, -1)}: ${body.detail}`;
    }
  } catch {
    // El cuerpo no es JSON: se usa el mensaje genérico.
  }
  return fallback;
}

export function SearchTab() {
  const [query, setQuery] = useState("");
  const [searchMode, setSearchMode] = useState<SearchMode>("search");
  const [torrentUrl, setTorrentUrl] = useState("");
  const [fileName, setFileName] = useState("");
  const [spanishOnly, setSpanishOnly] = useState(true);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<{
    type: "loading" | "error" | "success";
    text: string;
  } | null>(null);
  const [downloading, setDownloading] = useState<Set<string>>(new Set());

  const sizeMB = (bytes: number): string =>
    (bytes / 1024 / 1024).toFixed(2) + " MB";

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const term = query.trim();
    if (!term) {
      setStatus({ type: "error", text: "Introduce un título para buscar." });
      return;
    }
    setError(null);
    setStatus({ type: "loading", text: `Buscando «${term}»...` });
    setLoading(true);
    try {
      const data = await apiClient.post<SearchResultItem[]>("/search/torrents", {
        query: term,
        limit: 20,
      });
      const items = Array.isArray(data) ? data : [];
      setResults(items);
      setStatus({
        type: "success",
        text: items.length
          ? `${items.length} resultado(s) encontrado(s).`
          : "No se encontraron resultados.",
      });
    } catch (err) {
      setStatus({ type: "error", text: describeSearchError(err) });
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async (item: SearchResultItem) => {
    const source = item.magnet_url ?? item.torrent_url;
    if (!source) return;
    setDownloading((prev) => {
      const n = new Set(prev);
      n.add(item.guid);
      return n;
    });
    try {
      await apiClient.post(
        `/downloads/torrents?source=${encodeURIComponent(source)}`,
        undefined,
      );
    } finally {
      setDownloading((prev) => {
        const n = new Set(prev);
        n.delete(item.guid);
        return n;
      });
    }
  };

  return (
    <section className={styles.searchPanel}>
      {/* Modos de búsqueda (recuperados del placeholder de Fase 5) */}
      <div className={styles.searchTabs} role="tablist">
        <button
          className={`${styles.searchTab} ${
            searchMode === "search" ? styles.searchTabActive : ""
          }`}
          onClick={() => {
            setSearchMode("search");
            setStatus(null);
          }}
          role="tab"
          aria-selected={searchMode === "search"}
        >
          Buscar película
        </button>
        <button
          className={`${styles.searchTab} ${
            searchMode === "url" ? styles.searchTabActive : ""
          }`}
          onClick={() => {
            setSearchMode("url");
            setStatus(null);
          }}
          role="tab"
          aria-selected={searchMode === "url"}
        >
          URL directa
        </button>
        <button
          className={`${styles.searchTab} ${
            searchMode === "upload" ? styles.searchTabActive : ""
          }`}
          onClick={() => {
            setSearchMode("upload");
            setStatus(null);
          }}
          role="tab"
          aria-selected={searchMode === "upload"}
        >
          Subir .torrent
        </button>
      </div>

      {/* Barra de búsqueda (modo película) */}
      {searchMode === "search" && (
        <div className={styles.searchInputGroup}>
          <input
            type="text"
            className={styles.searchInput}
            placeholder="Buscar película (ej: The Matrix 1999)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleSearch(e);
            }}
          />
          <button
            className={styles.searchButton}
            type="button"
            onClick={handleSearch}
            disabled={loading}
          >
            {loading ? "Buscando…" : "Buscar"}
          </button>
        </div>
      )}

      {/* Modo URL directa */}
      {searchMode === "url" && (
        <div className={styles.searchInputGroup}>
          <input
            type="text"
            className={styles.searchInput}
            placeholder="Pegar URL magnet o torrent..."
            value={torrentUrl}
            onChange={(e) => setTorrentUrl(e.target.value)}
            disabled={loading}
          />
          <button
            className={styles.searchButton}
            type="button"
            disabled={loading || !torrentUrl.trim()}
            onClick={() => {
              const source = torrentUrl.trim();
              setDownloading((prev) => {
                const n = new Set(prev);
                n.add(source);
                return n;
              });
              apiClient
                .post(
                  `/downloads/torrents?source=${encodeURIComponent(source)}`,
                  undefined,
                )
                .finally(() => {
                  setDownloading((prev) => {
                    const n = new Set(prev);
                    n.delete(source);
                    return n;
                  });
                });
            }}
          >
            Descargar
          </button>
        </div>
      )}

      {/* Modo subir .torrent */}
      {searchMode === "upload" && (
        <div className={styles.searchInputGroup}>
          <label className={styles.torrentFileLabel}>
            <input
              type="file"
              accept=".torrent"
              style={{ display: "none" }}
              onChange={(e) =>
                setFileName(e.target.files?.[0]?.name ?? "")
              }
            />
            <span
              className={styles.torrentFilePlaceholder}
              style={
                fileName
                  ? { color: "var(--a-text-1)", fontStyle: "normal" }
                  : undefined
              }
            >
              {fileName || "Ningún archivo seleccionado"}
            </span>
            <button className={styles.searchButton} type="button">
              Elegir archivo
            </button>
          </label>
        </div>
      )}

      {/* Selector de categoría / filtro (recuperado) */}
      <div className={styles.categorySelector}>
        <label className={styles.filterToggle}>
          <input
            type="checkbox"
            checked={spanishOnly}
            onChange={(e) => setSpanishOnly(e.target.checked)}
          />
          <span className={styles.filterSlider} />
          <span className={styles.filterLabel}>
            Mostrar solo resultados en español
          </span>
        </label>
      </div>

      {/* Área de estado (recuperado) */}
      {status && (
        <div
          className={
            status.type === "loading"
              ? `${styles.searchStatus} ${styles.searchStatusLoading}`
              : status.type === "success"
              ? `${styles.searchStatus} ${styles.searchStatusSuccess}`
              : `${styles.searchStatus} ${styles.searchStatusError}`
          }
        >
          {status.text}
        </div>
      )}

      {error && (
        <div className={`${styles.searchStatus} ${styles.searchStatusError}`}>
          {error}
        </div>
      )}

      {/* Tabla de resultados */}
      {results.length > 0 && (
        <div className={styles.tableWrapper}>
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
                  <td data-label="Indexer">{r.indexer}</td>
                  <td data-label="Seeders">{r.seeders}</td>
                  <td data-label="Leechers">{r.leechers}</td>
                  <td data-label="Tamaño">{sizeMB(r.size)}</td>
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
  );
}
