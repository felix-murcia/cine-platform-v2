"use client";

import { useState } from "react";
import { Search, Download, Sparkles, RefreshCw, History } from "lucide-react";
import styles from "./page.module.css";

interface DownloadItem {
  id: string;
  title: string;
  status: "downloading" | "completed" | "pending" | "failed";
  progress: number;
  speed: string;
  size: string;
  eta: string;
}

const DOWNLOADS: DownloadItem[] = [
  { id: "1", title: "The Matrix 1999", status: "downloading", progress: 58, speed: "2.4 MB/s", size: "1.4 GB", eta: "12 min" },
  { id: "2", title: "Inception 2010", status: "completed", progress: 100, speed: "5.6 MB/s", size: "2.1 GB", eta: "—" },
  { id: "3", title: "Interstellar 2014", status: "pending", progress: 42, speed: "1.1 MB/s", size: "3.2 GB", eta: "45 min" },
];

const OPTIMIZATIONS: DownloadItem[] = [
  { id: "o1", title: "The Matrix 1999 - Optimizado", status: "completed", progress: 100, speed: "—", size: "850 MB", eta: "—" },
];

const CATEGORIES = ["Películas", "Series", "Documentales", "Animación", "Música", "Libros", "Software"];

const TORRENT_RESULTS = [
  { id: "t1", title: "The Matrix 1999 1080p BluRay x264", indexer: "1337x", seeders: 842, leechers: 23, size: "1.4 GB", category: "Películas", spanish: true },
  { id: "t2", title: "The Matrix Reloaded 2003 1080p WEB-DL", indexer: "RARBG", seeders: 431, leechers: 12, size: "2.1 GB", category: "Películas", spanish: false },
  { id: "t3", title: "The Matrix Revolutions 2003 720p HDRip", indexer: "YTS", seeders: 128, leechers: 4, size: "1.1 GB", category: "Películas", spanish: true },
  { id: "t4", title: "Inception 2010 2160p UHD BluRay", indexer: "1337x", seeders: 1520, leechers: 61, size: "8.4 GB", category: "Películas", spanish: true },
  { id: "t5", title: "Interstellar 2014 1080p BluRay x265", indexer: "RARBG", seeders: 967, leechers: 33, size: "3.2 GB", category: "Películas", spanish: false },
  { id: "t6", title: "El Padrino 1972 1080p Castellano", indexer: "MejorTorrent", seeders: 214, leechers: 8, size: "2.7 GB", category: "Películas", spanish: true },
  { id: "t7", title: "Breaking Bad S01-S05 1080p WEB-DL", indexer: "YTS", seeders: 640, leechers: 19, size: "24.6 GB", category: "Series", spanish: true },
  { id: "t8", title: "Planet Earth II 2016 2160p Documental", indexer: "1337x", seeders: 88, leechers: 2, size: "12.1 GB", category: "Documentales", spanish: false },
];

const TabIcons: Record<string, React.ElementType> = {
  search: Search,
  downloads: Download,
  optimizations: Sparkles,
  sync: RefreshCw,
  history: History,
};

const statusLabel = (s: DownloadItem["status"]): string => {
  switch (s) {
    case "downloading": return "Descargando";
    case "completed": return "Completado";
    case "pending": return "Pendiente";
    case "failed": return "Fallido";
  }
  return "";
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
  const [results, setResults] = useState<typeof TORRENT_RESULTS | null>(null);
  const [addedIds, setAddedIds] = useState<string[]>([]);

  const performSearch = () => {
    const term = query.trim();
    if (!term) { setStatus({ type: "error", text: "Introduce un título para buscar." }); setResults(null); return; }
    setStatus({ type: "loading", text: `Buscando «${term}»...` });
    setResults(null);
    const tokens = term.toLowerCase().split(/\s+/).filter((t) => t.length > 2);
    setTimeout(() => {
      const found = TORRENT_RESULTS.filter((r) => {
        const title = r.title.toLowerCase();
        const matchesTerm = tokens.length === 0 || tokens.every((t) => title.includes(t));
        const matchesCategory = !category || r.category === category;
        const matchesSpanish = !spanishOnly || r.spanish;
        return matchesTerm && matchesCategory && matchesSpanish;
      });
      setResults(found);
      setStatus(found.length > 0
        ? { type: "success", text: `${found.length} resultados encontrados para ${term}.` }
        : { type: "error", text: `Sin resultados para ${term}.` });
    }, 900);
  };

  return (
    <div className={styles.downloadsPage}>
      {/* Page topbar */}
      <div className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Contenido</span>
          <h1 className={styles.pageHeading}>Descargas y Optimización</h1>
        </div>
        <div className={styles.dlTopbarMeta}>
          <span id="active-downloads-count">{DOWNLOADS.filter(d => d.status === "downloading").length}</span>
          <span className={styles.dlTopbarDivider}>·</span>
          <span id="active-optimizations-count">{OPTIMIZATIONS.filter(o => o.status === "downloading").length}</span> optimizaciones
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
        ].map(tab => (
          <button
            key={tab.key}
            className={`${styles.dlTab} ${activeTab === tab.key ? styles.active : ""}`}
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
      <div className={`${styles.dlTabContent} ${activeTab === "search" ? styles.active : ""}`}>
        <div className={styles.searchPanel}>
          {/* Search Mode Tabs */}
          <div className={styles.searchTabs} role="tablist">
            <button
              className={`${styles.searchTab} ${searchMode === "search" ? styles.active : ""}`}
              onClick={() => { setSearchMode("search"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "search"}
            >
              Buscar película
            </button>
            <button
              className={`${styles.searchTab} ${searchMode === "url" ? styles.active : ""}`}
              onClick={() => { setSearchMode("url"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "url"}
            >
              URL directa
            </button>
            <button
              className={`${styles.searchTab} ${searchMode === "upload" ? styles.active : ""}`}
              onClick={() => { setSearchMode("upload"); setStatus(null); }}
              role="tab"
              aria-selected={searchMode === "upload"}
            >
              Subir .torrent
            </button>
          </div>

          {/* Search Input - Buscar */}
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

          {/* Search Input - URL Directa */}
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

          {/* Search Input - Subir .torrent */}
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
                  style={fileName ? { color: "var(--o-text-1)", fontStyle: "normal" } : undefined}
                >
                  {fileName || "Ningún archivo seleccionado"}
                </span>
                <button className={styles.searchButton} type="button">Elegir archivo</button>
              </label>
            </div>
          )}

          {/* Spanish Filter */}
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

          {/* Status Message */}
          {status && <div className={`${styles.searchStatus} ${styles[status.type]}`}>{status.text}</div>}

          {/* Results Section */}
          <div className={styles.resultsSection}>
            <div className={styles.resultsGrid}>
              {results === null ? (
                <div className={styles.noResults}>
                  <div className={styles.noResultsIcon}>🎬</div>
                  <h3>Busca una película</h3>
                  <p>Introduce un título y pulsa Buscar para ver resultados.</p>
                </div>
              ) : results.length === 0 ? (
                <div className={styles.noResults}>
                  <div className={styles.noResultsIcon}>🔍</div>
                  <h3>Sin resultados</h3>
                  <p>Prueba con otro título, categoría o desactiva el filtro de español.</p>
                </div>
              ) : (
                results.map((r) => {
                  const added = addedIds.includes(r.id);
                  return (
                    <div key={r.id} className={styles.resultCard}>
                      <div className={styles.resultHeader}>
                        <h3 className={styles.resultTitle}>{r.title}</h3>
                        <span className={styles.resultIndexer}>{r.indexer}</span>
                      </div>
                      <div className={styles.resultMeta}>
                        <span className={`${styles.resultMetaItem} ${styles.seeders} ${r.seeders === 0 ? styles.deadSeeders : ""}`}>
                          ▲ {r.seeders} seeders
                        </span>
                        <span className={styles.resultMetaItem}>▼ {r.leechers} leechers</span>
                        <span className={`${styles.resultMetaItem} ${styles.size}`}>{r.size}</span>
                        {r.spanish && <span className={styles.resultMetaItem}>🇪🇸 Español</span>}
                      </div>
                      <div className={styles.resultActions}>
                        <button
                          className={styles.btnDownload}
                          onClick={() => setAddedIds((prev) => [...prev, r.id])}
                          disabled={added}
                        >
                          <Download size={16} />
                          {added ? "Añadida" : "Descargar"}
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* TAB: DESCARGAS / OPTIMIZACIONES / SYNC / HISTORIAL (combined since they share layout) */}
      <div className={`${styles.dlTabContent} ${activeTab !== "search" ? styles.active : ""}`}>
        {/* Descargas Activas */}
        <div className={styles.dlSectionHeader}>
          <h2>Descargas Activas</h2>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
            <button className={styles.dlBtnAction} style={{ background: "var(--o-accent)", color: "#0b0b10" }}>+ Optimizar archivo</button>
          </div>
        </div>
        {DOWNLOADS.length > 0 ? (
          <div className={styles.dlProcessList}>
            {DOWNLOADS.map(d => (
              <div key={d.id} className={styles.dlDownloadItem}>
                <div className={styles.dlDownloadHeader}>
                  <span className={styles.dlDownloadTitle}>{d.title}</span>
                  <span className={`${styles.dlStatus} ${d.status}`}>{statusLabel(d.status)}</span>
                </div>
                <div className={styles.dlInfoRow}>
                  <div className={styles.dlProgress}>
                    <div className={styles.dlProgressContainer}>
                      <div className={styles.dlProgressBar} style={{ width: `${d.progress}%` }} />
                    </div>
                    <div className={styles.dlProgressLabel}>
                      <span>{d.progress}%</span>
                      <span>{d.size}</span>
                    </div>
                  </div>
                  <div className={styles.dlStats}>
                    <div className={styles.dlStatItem}>
                      <span className={styles.dlStatIcon}>⚡</span>
                      <span>{d.speed}</span>
                    </div>
                    <div className={styles.dlStatItem}>
                      <span className={styles.dlStatIcon}>⏱</span>
                      <span>{d.eta}</span>
                    </div>
                  </div>
                  <div className={styles.dlActions}>
                    <button className={`${styles.dlBtnAction} ${styles.dlCancel}`} title="Cancelar">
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
            <div className={styles.dlEmptyIcon}>
              <Download size={32} />
            </div>
            <h3>No hay descargas activas</h3>
            <p>Busca una película para comenzar a descargar.</p>
          </div>
        )}

        {/* Optimizaciones Activas */}
        <div className={styles.dlSectionHeader}>
          <h2>Optimizaciones Activas</h2>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
            <button className={styles.dlBtnAction} style={{ background: "var(--o-accent)", color: "#0b0b10" }}>+ Optimizar archivo</button>
          </div>
        </div>
        {OPTIMIZATIONS.length > 0 ? (
          <div className={styles.dlProcessList}>
            {OPTIMIZATIONS.map(o => (
              <div key={o.id} className={styles.dlDownloadItem}>
                <div className={styles.dlDownloadHeader}>
                  <span className={styles.dlDownloadTitle}>{o.title}</span>
                  <span className={`${styles.dlStatus} ${o.status}`}>{statusLabel(o.status)}</span>
                </div>
                <div className={styles.dlInfoRow}>
                  <div className={styles.dlProgress}>
                    <div className={styles.dlProgressContainer}>
                      <div className={styles.dlProgressBar} style={{ width: `${o.progress}%` }} />
                    </div>
                    <div className={styles.dlProgressLabel}>
                      <span>{o.progress}%</span>
                      <span>{o.size}</span>
                    </div>
                  </div>
                  <div className={styles.dlStats}>
                    <div className={styles.dlStatItem}>
                      <span className={styles.dlStatIcon}>⚡</span>
                      <span>{o.speed}</span>
                    </div>
                  </div>
                  <div className={styles.dlActions}>
                    <button className={`${styles.dlBtnAction} ${styles.dlCancel}`} title="Cancelar">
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
            <div className={styles.dlEmptyIcon}>
              <Sparkles size={32} />
            </div>
            <h3>No hay optimizaciones activas</h3>
            <p>Las optimizaciones inician automáticamente después de descargar.</p>
          </div>
        )}

        {/* Sincronizador */}
        <div className={styles.dlSectionHeader}>
          <h2>Sincronizador Automático de Subtítulos</h2>
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <input type="text" placeholder="Buscar película..." className={styles.dlSyncInput} />
            <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
          </div>
        </div>

        {/* Historial */}
        <div className={styles.dlSectionHeader}>
          <h2>Historial</h2>
          <button className={styles.dlBtnAction} onClick={() => {}}>Actualizar</button>
        </div>
        <div className={styles.dlEmptyState}>
          <div className={styles.dlEmptyIcon}>
            <History size={32} />
          </div>
          <h3>Sin historial</h3>
          <p>Los procesos completados aparecerán aquí.</p>
        </div>
      </div>
    </div>
  );
}