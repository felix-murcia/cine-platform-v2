"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { useAddTorrent } from "@/components/DownloadsList";
import { Search, Download, Sparkles, RefreshCw, History } from "lucide-react";
import styles from "./page.module.css";

interface TorrentItem {
  id: number;
  name: string;
  hash: string;
  status: string;
  progress: number;
  size_total: number;
  size_downloaded: number;
  rate_download: number;
  eta: number;
  category: string | null;
  download_dir: string | null;
}

interface OptimizationJob {
  id: string;
  movie_id: string;
  status: string;
  profile: string;
  result_file_path?: string | null;
  error_message?: string | null;
  created_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

interface SearchResultItem {
  guid: string;
  title: string;
  indexer: string;
  size: number;
  seeders: number;
  leechers: number;
  magnet_url: string | null;
  torrent_url: string | null;
  language?: string;
}

function useDownloads() {
  return useQuery({
    queryKey: ["downloads"],
    queryFn: async () => apiClient.get<TorrentItem[]>("/downloads/torrents"),
    retry: false,
    refetchInterval: 3000,
  });
}

function useOptimizationJobs() {
  return useQuery({
    queryKey: ["optimization-jobs"],
    queryFn: async () => apiClient.get<OptimizationJob[]>("/optimizer/jobs"),
    retry: false,
    refetchInterval: 3000,
  });
}

const CATEGORIES = ["Películas", "Series", "Documentales", "Animación", "Música", "Libros", "Software"];

const DOWNLOAD_CATEGORY_DEFAULT = "Películas";

const TabIcons: Record<string, React.ElementType> = {
  search: Search,
  downloads: Download,
  optimizations: Sparkles,
  sync: RefreshCw,
  history: History,
};

const STATUS_CLASS: Record<string, string> = {
  stopped: styles.dlStatusStopped,
  check_wait: styles.dlStatusCheckWait,
  checking: styles.dlStatusChecking,
  download_wait: styles.dlStatusDownloadWait,
  downloading: styles.dlStatusDownloading,
  seed_wait: styles.dlStatusSeedWait,
  seeding: styles.dlStatusSeeding,
  completed: styles.dlStatusCompleted,
  pending: styles.dlStatusPending,
  failed: styles.dlStatusFailed,
};

const statusLabel = (s: string): string => {
  switch (s) {
    case "stopped": return "Detenido";
    case "check_wait": return "Esperando verificación";
    case "checking": return "Verificando";
    case "download_wait": return "En cola";
    case "downloading": return "Descargando";
    case "seed_wait": return "Esperando compartir";
    case "seeding": return "Compartiendo";
    default: return s;
  }
};

const handleSearch = () => alert("Buscar película - pendiente");
const handleDirectUrl = () => alert("URL añadida a la cola - pendiente");
const handleUpload = () => alert("Archivo .torrent añadido - pendiente");

export default function DownloadsPage() {
  const [activeTab, setActiveTab] = useState<"search" | "downloads" | "optimizations" | "sync" | "history">("search");
  const [searchMode, setSearchMode] = useState<"search" | "url" | "upload">("search");
  const [query, setQuery] = useState("");
  const [torrentUrl, setTorrentUrl] = useState("");
  const [fileName, setFileName] = useState("");
  const [category, setCategory] = useState("");
  const [spanishOnly, setSpanishOnly] = useState(true);
  const [status, setStatus] = useState<{ type: "loading" | "error" | "success"; text: string } | null>(null);
  const [downloadStatus, setDownloadStatus] = useState<{ type: "loading" | "error" | "success"; text: string } | null>(null);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [currentPage, setCurrentPage] = useState(1);
  const resultsPerPage = 20;

  const isSpanishResult = (r: SearchResultItem): boolean => {
    const l = (r.language || "").toLowerCase();
    // Si se detectó un idioma distinto a español/latino/castellano, excluir.
    // Incluir: español detectado, multiidioma, o idioma no detectado (null).
    if (l && !l.includes("español") && !l.includes("castellano") && !l.includes("latino") && !l.includes("multiidioma")) {
      return false;
    }
    return true;
  };

  const filteredResults = spanishOnly
    ? results.filter(isSpanishResult)
    : results;

  const totalPages = Math.max(1, Math.ceil(filteredResults.length / resultsPerPage));
  const currentResults = filteredResults.slice(
    (currentPage - 1) * resultsPerPage,
    currentPage * resultsPerPage,
  );

  const prevPage = () => { if (currentPage > 1) setCurrentPage(currentPage - 1); };
  const nextPage = () => { if (currentPage < totalPages) setCurrentPage(currentPage + 1); };

  const { data: torrents, isLoading: downloadsLoading, error: downloadsError } = useDownloads();
  const { data: jobs, isLoading: jobsLoading, error: jobsError } = useOptimizationJobs();
  const addTorrent = useAddTorrent();

  const performSearch = async () => {
    const term = query.trim();
    if (!term) { setStatus({ type: "error", text: "Introduce un título para buscar." }); return; }
    setStatus({ type: "loading", text: `Buscando «${term}»...` });
    setCurrentPage(1);
    try {
      const data = await apiClient.post<SearchResultItem[]>("/search/torrents", { query: term, limit: 100 });
      const items = Array.isArray(data) ? data : [];
      setResults(items);
      const matchesSpanish = spanishOnly ? items.filter(isSpanishResult).length : items.length;
      setStatus({ type: "success", text: `${matchesSpanish} resultado(s) encontrado(s).` });
    } catch {
      setStatus({ type: "error", text: "No se pudieron obtener los resultados de búsqueda." });
    }
  };

  const getDownloadSource = (r: SearchResultItem): string | null =>
    r.magnet_url ?? r.torrent_url ?? null;

  const classifyApiError = (e: unknown): { status?: number; message: string } => {
    if (e instanceof Error) {
      const m = e.message.match(/^API error (\d+): (.*)$/);
      if (m) return { status: Number(m[1]), message: m[2] };
      return { message: e.message };
    }
    return { message: String(e) };
  };

  const handleDownload = async (r: SearchResultItem) => {
    const source = getDownloadSource(r);
    if (!source) return;
    setDownloadStatus({ type: "loading", text: `Iniciando descarga de "${r.title}"...` });
    try {
      await addTorrent.mutateAsync({
        source,
        category: DOWNLOAD_CATEGORY_DEFAULT,
      });
      setDownloadStatus({ type: "success", text: `Descarga iniciada: ${r.title}` });
    } catch (e) {
      const { status: s, message } = classifyApiError(e);
      const isClientError = s !== undefined && s >= 400 && s < 500;
      setDownloadStatus({
        type: "error",
        text: isClientError
          ? `Error de solicitud: ${message}`
          : `Error del servidor o red: ${message}`,
      });
    }
  };

  const sizeMB = (bytes: number): string => (bytes / 1024 / 1024).toFixed(1) + " MB";
  const speedStr = (bps: number): string => {
    if (bps < 1024) return bps + " B/s";
    if (bps < 1024 * 1024) return (bps / 1024).toFixed(1) + " KB/s";
    return (bps / 1024 / 1024).toFixed(1) + " MB/s";
  };
  return (
    <div className={styles.downloadsPage}>
      {/* Page topbar */}
      <div className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Contenido</span>
          <h1 className={styles.pageHeading}>Descargas y Optimización</h1>
        </div>
        <div className={styles.dlTopbarMeta} style={{ textAlign: "right" }}>
          <span id="active-downloads-count">
            {downloadsLoading ? "–" : (torrents?.filter((t) => t.status === "downloading" || t.status === "seeding").length ?? 0)}
          </span>{" "}
          descargas activas
          <span className={styles.dlTopbarDivider}>·</span>
          <span id="active-optimizations-count">
            {jobsLoading ? "–" : (jobs?.length ?? 0)}
          </span>{" "}
          optimizaciones
        </div>
      </div>

      {/* Main Tabs */}
      <div className={styles.dlTabs} role="tablist">
        {[
          { key: "search" as const, label: "Buscar", icon: Search },
          { key: "downloads" as const, label: "Descargas", icon: Download },
          { key: "optimizations" as const, label: "Optimizaciones", icon: Sparkles },
          { key: "sync" as const, label: "Sincronizador", icon: RefreshCw },
          { key: "history" as const, label: "Historial", icon: History },
        ].map((tab) => (
          <button
            key={tab.key}
            className={`${styles.dlTab} ${activeTab === tab.key ? styles.dlTabActive : ""}`}
            onClick={() => setActiveTab(tab.key)}
            role="tab"
            aria-selected={activeTab === tab.key}
          >
            <tab.icon className={styles.tabIcon} />
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB: BUSCAR */}
      <div className={`${styles.dlTabContent} ${activeTab === "search" ? styles.dlTabContentActive : ""}`}>
        <div className={styles.searchPanel}>
          <div className={styles.searchTabs} role="tablist">
            <button
              className={`${styles.searchTab} ${searchMode === "search" ? styles.searchTabActive : ""}`}
              onClick={() => { setSearchMode("search"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "search"}
            >
              Buscar película
            </button>
            <button
              className={`${styles.searchTab} ${searchMode === "url" ? styles.searchTabActive : ""}`}
              onClick={() => { setSearchMode("url"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "url"}
            >
              URL directa
            </button>
            <button
              className={`${styles.searchTab} ${searchMode === "upload" ? styles.searchTabActive : ""}`}
              onClick={() => { setSearchMode("upload"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "upload"}
            >
              Subir .torrent
            </button>
          </div>

          {searchMode === "search" && (
            <div className={styles.searchInputGroup}>
              <input
                type="text"
                className={styles.searchInput}
                placeholder="Buscar película (ej: The Matrix 1999)..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") performSearch(); }}
              />
              <button className={styles.searchButton} onClick={performSearch}>Buscar</button>
            </div>
          )}

          {searchMode === "url" && (
            <div className={styles.searchInputGroup}>
              <input
                type="text"
                className={styles.searchInput}
                placeholder="Pegar URL magnet o torrent..."
                value={torrentUrl}
                onChange={(e) => setTorrentUrl(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") handleDirectUrl(); }}
              />
              <button className={styles.searchButton} onClick={handleDirectUrl}>Descargar</button>
            </div>
          )}

          {searchMode === "upload" && (
            <div className={styles.searchInputGroup}>
              <label className={styles.torrentFileLabel}>
                <input
                  type="file"
                  accept=".torrent"
                  style={{ display: "none" }}
                  onChange={(e) => setFileName(e.target.files?.[0]?.name ?? "")}
                />
                <span
                  className={styles.torrentFilePlaceholder}
                  style={fileName ? { color: "var(--a-text-1)", fontStyle: "normal" } : undefined}
                >
                  {fileName || "Ningún archivo seleccionado"}
                </span>
                <button className={styles.searchButton} type="button">Elegir archivo</button>
              </label>
            </div>
          )}

          <div className={styles.categorySelector}>
            <label className={styles.filterToggle}>
              <input
                type="checkbox"
                checked={spanishOnly}
                onChange={(e) => setSpanishOnly(e.target.checked)}
              />
              <span className={styles.filterSlider} />
              <span className={styles.filterLabel}>Mostrar solo resultados en español</span>
            </label>
          </div>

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

          {downloadStatus && (
            <div
              className={
                downloadStatus.type === "loading"
                  ? `${styles.searchStatus} ${styles.searchStatusLoading}`
                  : downloadStatus.type === "success"
                  ? `${styles.searchStatus} ${styles.searchStatusSuccess}`
                  : `${styles.searchStatus} ${styles.searchStatusError}`
              }
            >
              {downloadStatus.text}
            </div>
          )}

          {/* Tabla de resultados con paginación */}
          {results.length > 0 && (
            <div className={styles.searchResults}>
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
                  {currentResults.map((r) => (
                    <tr key={r.guid}>
                      <td>{r.title}</td>
                      <td>{r.indexer}</td>
                      <td>{r.seeders}</td>
                      <td>{r.leechers}</td>
                      <td>{(r.size / 1024 / 1024).toFixed(2)} MB</td>
                      <td>
                        <button
                          className={styles.searchButton}
                          onClick={() => handleDownload(r)}
                          disabled={
                            !getDownloadSource(r) ||
                            downloadStatus?.type === "loading"
                          }
                        >
                          Descargar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* Paginación */}
              <div className={styles.searchPagination}>
                <span>{currentPage} de {totalPages}</span>
                <div className={styles.searchPaginationControls}>
                  <button
                    className={styles.searchPaginationBtn}
                    onClick={prevPage}
                    disabled={currentPage === 1}
                  >
                    Anterior
                  </button>
                  <button
                    className={styles.searchPaginationBtn}
                    onClick={nextPage}
                    disabled={currentPage === totalPages}
                  >
                    Siguiente
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* TAB: DESCARGAS */}
      {activeTab === "downloads" && (
        <div className={`${styles.dlTabContent} ${styles.dlTabContentActive}`}>
          <div className={styles.dlSectionHeader}>
            <h2 className={styles.cardHeaderTitle}>Descargas Activas</h2>
            <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
          </div>
          {downloadsLoading ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <h3>Cargando descargas...</h3>
            </div>
          ) : downloadsError ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <h3>Error cargando descargas</h3>
            </div>
          ) : (torrents?.length ?? 0) > 0 ? (
            <div className={styles.dlProcessList}>
              {torrents!.map((t) => (
                <div key={t.id} className={styles.dlDownloadItem}>
                  <div className={styles.dlDownloadHeader}>
                    <span className={styles.dlDownloadTitle}>{t.name}</span>
                    <span className={`${styles.dlStatus} ${STATUS_CLASS[t.status] || styles.dlStatusPending}`}>{statusLabel(t.status)}</span>
                  </div>
                  <div className={styles.dlInfoRow}>
                    <div className={styles.dlProgress}>
                      <div className={styles.dlProgressContainer}>
                        <div className={styles.dlProgressBar} style={{ width: `${t.progress}%` }} />
                      </div>
                      <div className={styles.dlProgressLabel}>
                        <span>{t.progress}%</span>
                        <span>{sizeMB(t.size_total)}</span>
                      </div>
                    </div>
                    <div className={styles.dlStats}>
                      <div className={styles.dlStatItem}>
                        <svg className={styles.dlStatIcon} width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
                        </svg>
                        <span>{speedStr(t.rate_download)}</span>
                      </div>
                      <div className={styles.dlStatItem}>
                        <svg className={styles.dlStatIcon} width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <circle cx="12" cy="12" r="10" />
                          <polyline points="12 6 12 12 16 14" />
                        </svg>
                        <span>{t.eta}s</span>
                      </div>
                    </div>
                    <div className={styles.dlActions}>
                      <button className={`${styles.dlBtnAction} ${styles.dlBtnCancel}`} title="Cancelar">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <line x1="18" y1="6" x2="6" y2="18" />
                          <line x1="6" y1="6" x2="18" y2="18" />
                        </svg>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <h3>No hay descargas activas</h3>
              <p>Busca una película para comenzar a descargar.</p>
            </div>
          )}
        </div>
      )}

      {/* TAB: OPTIMIZACIONES */}
      {activeTab === "optimizations" && (
        <div className={`${styles.dlTabContent} ${styles.dlTabContentActive}`}>
          <div className={styles.dlSectionHeader}>
            <h2 className={styles.cardHeaderTitle}>Optimizaciones Activas</h2>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
              <button
                className={`${styles.dlBtnAction} ${styles.dlBtnPrimary}`}
                onClick={() => {}}
              >
                + Optimizar archivo
              </button>
            </div>
          </div>
          {jobsLoading ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
              </svg>
              <h3>Cargando optimizaciones...</h3>
            </div>
          ) : jobsError ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
              </svg>
              <h3>Error cargando optimizaciones</h3>
            </div>
          ) : (jobs?.length ?? 0) > 0 ? (
            <div className={styles.dlProcessList}>
              {jobs!.map((j) => (
                <div key={j.id} className={styles.dlDownloadItem}>
                  <div className={styles.dlDownloadHeader}>
                    <span className={styles.dlDownloadTitle}>{j.profile} — {j.movie_id}</span>
                    <span className={`${styles.dlStatus} ${j.status === "downloading" ? styles.dlStatusDownloading : j.status === "completed" ? styles.dlStatusCompleted : j.status === "pending" ? styles.dlStatusPending : styles.dlStatusFailed}`}>{statusLabel(j.status)}</span>
                  </div>
                  <div className={styles.dlInfoRow}>
                    <div className={styles.dlProgress}>
                      <div className={styles.dlProgressContainer}>
                        <div className={styles.dlProgressBar} style={{ width: "100%" }} />
                      </div>
                      <div className={styles.dlProgressLabel}>
                        <span>100%</span>
                        <span>{j.result_file_path ?? "—"}</span>
                      </div>
                    </div>
                    <div className={styles.dlStats}>
                      <div className={styles.dlStatItem}>
                        <svg className={styles.dlStatIcon} width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
                        </svg>
                        <span>{j.status}</span>
                      </div>
                    </div>
                    <div className={styles.dlActions}>
                      <button className={`${styles.dlBtnAction} ${styles.dlBtnCancel}`} title="Cancelar">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <line x1="18" y1="6" x2="6" y2="18" />
                          <line x1="6" y1="6" x2="18" y2="18" />
                        </svg>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
              </svg>
              <h3>No hay optimizaciones activas</h3>
              <p>Las optimizaciones inician automáticamente después de descargar.</p>
            </div>
          )}
        </div>
      )}

      {/* TAB: SINCRONIZADOR */}
      {activeTab === "sync" && (
        <div className={`${styles.dlTabContent} ${styles.dlTabContentActive}`}>
          <div className={styles.dlSectionHeader}>
            <h2 className={styles.cardHeaderTitle}>Sincronizador Automático de Subtítulos</h2>
            <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
              <input type="text" placeholder="Buscar película..." className={styles.dlSyncInput} />
              <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
            </div>
          </div>
          <div className={styles.historyList} id="sync-list" />
        </div>
      )}

      {/* TAB: HISTORIAL */}
      {activeTab === "history" && (
        <div className={`${styles.dlTabContent} ${styles.dlTabContentActive}`}>
          <div className={styles.dlSectionHeader}>
            <h2 className={styles.cardHeaderTitle}>Historial</h2>
            <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
          </div>
          <div className={styles.historyList} id="history-list" />
          <div id="history-pagination" className="pagination" />
          <div className={styles.dlEmptyState} id="no-history" style={{ display: "none" }}>
            <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
              <polyline points="10 9 9 9 8 9" />
            </svg>
            <h3>Sin historial</h3>
            <p>Los procesos completados aparecerán aquí.</p>
          </div>
        </div>
      )}
    </div>
  );
}
