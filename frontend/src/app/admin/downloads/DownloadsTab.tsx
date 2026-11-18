"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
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
  seeders: number;
}

const statusLabel = (s: string): string => {
  switch (s) {
    case "downloading": return "Descargando";
    case "completed": return "Completado";
    case "seeding": return "Compartiendo";
    case "pending": return "Pendiente";
    case "failed": return "Fallido";
    default: return s;
  }
};

const speedStr = (bps: number): string => {
  if (bps < 1024) return bps + " B/s";
  if (bps < 1024 * 1024) return (bps / 1024).toFixed(1) + " KB/s";
  return (bps / 1024 / 1024).toFixed(1) + " MB/s";
};

const canRemoveTorrent = (status: string): boolean => status === "stopped";

export function DownloadsTab() {
  const { data: torrents = [], isLoading, error } = useQuery({
    queryKey: ["downloads"],
    queryFn: async () => {
      const data = await apiClient.get<TorrentItem[]>("/downloads/torrents?status=all");
      return Array.isArray(data) ? data : [];
    },
    retry: false,
    refetchInterval: 5000,
  });

  const handleStop = (id: number) =>
    apiClient.post(`/downloads/torrents/${id}/stop`);
  const handleStart = (id: number) =>
    apiClient.post(`/downloads/torrents/${id}/start`);
  const handleRemove = (id: number) =>
    apiClient.delete(`/downloads/torrents/${id}`);

  return (
    <section className={styles.downloadsList}>
      {/* Descargas activas */}
      <div className={styles.dlSectionHeader}>
        <h2 className={styles.cardHeaderTitle}>Descargas Activas</h2>
        <button className={styles.dlBtnAction} onClick={() => {}}>
          Actualizar
        </button>
      </div>

      {isLoading && (
        <div className={styles.dlEmptyState}>
          <h3>Cargando descargas…</h3>
        </div>
      )}

      {error && (
        <div className={styles.dlEmptyState}>
          <h3>Error cargando descargas.</h3>
        </div>
      )}

      {torrents.length === 0 && !isLoading && !error && (
        <div className={styles.dlEmptyState}>
          <h3>No hay descargas activas.</h3>
          <p>Busca una película para comenzar a descargar.</p>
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
                      style={{
                        width: `${Math.min(100, Math.max(0, t.progress))}%`,
                      }}
                    />
                  </div>
                  {t.progress}%
                </td>
                <td>{speedStr(t.rate_download)}</td>
                <td>{t.seeders}</td>
                <td className={styles.dlActions}>
                  <button className={styles.dlBtnAction} onClick={() => handleStop(t.id)}>
                    Detener
                  </button>
                  <button className={styles.dlBtnAction} onClick={() => handleStart(t.id)}>
                    Iniciar
                  </button>
                  <button
                    className={`${styles.dlBtnAction} ${styles.dlBtnCancel}`}
                    onClick={() => handleRemove(t.id)}
                    disabled={!canRemoveTorrent(t.status)}
                    title={canRemoveTorrent(t.status) ? "Eliminar" : "Pausa la descarga para eliminarla"}
                    aria-label="Eliminar"
                  >
                    Eliminar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Sincronizador de subtítulos (recuperado, integrado en Descargas) */}
      <div className={styles.syncPanel}>
        <div className={styles.dlSectionHeader}>
          <h2 className={styles.cardHeaderTitle}>
            Sincronizador Automático de Subtítulos
          </h2>
          <button className={styles.dlBtnAction} onClick={() => {}}>
            Actualizar
          </button>
        </div>
        <div className={styles.syncInputGroup}>
          <input
            type="text"
            className={styles.syncInput}
            placeholder="Buscar película…"
          />
        </div>
        <div className={styles.syncList} id="sync-list" />
      </div>
    </section>
  );
}
