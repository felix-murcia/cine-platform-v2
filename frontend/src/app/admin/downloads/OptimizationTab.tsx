"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import styles from "./page.module.css";

interface Profile {
  id: string;
  name: string;
  description: string;
  parameters: Record<string, unknown>;
}

interface ActiveJob {
  id: string;
  status: string;
  progress: number;
  profile: string;
  movie_id: string;
}

interface HistoryEntry {
  id: string;
  movie_id: string;
  status: string;
  profile: string;
  progress: number;
  created_at?: string | null;
}

export function OptimizationTab() {
  const { data: profiles = [] } = useQuery({
    queryKey: ["optimizer-profiles"],
    queryFn: async () => {
      const data = await apiClient.get<Profile[]>("/optimizer/profiles");
      return Array.isArray(data) ? data : [];
    },
    retry: false,
  });

  const { data: active = [] } = useQuery({
    queryKey: ["optimizer-active"],
    queryFn: async () => {
      const data = await apiClient.get<ActiveJob[]>(
        "/optimizer/optimize-torrent/active",
      );
      return Array.isArray(data) ? data : [];
    },
    retry: false,
    refetchInterval: 5000,
  });

  const { data: history = [] } = useQuery({
    queryKey: ["optimizer-history-latest"],
    queryFn: async () => {
      const data = await apiClient.get<HistoryEntry[]>("/optimization-history/latest");
      return Array.isArray(data) ? data : [];
    },
    retry: false,
  });

  return (
    <section className={styles.optimizationPanel}>
      {/* Selector de perfiles */}
      <div className={styles.profileSelector}>
        <h3 className={styles.optSectionTitle}>Perfil de optimización</h3>
        <div className={styles.profileGrid}>
          {profiles.map((p) => (
            <div key={p.id} className={styles.profileCard}>
              <div className={styles.profileTitle}>{p.name}</div>
              <div className={styles.profileDescription}>{p.description}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Optimizaciones activas */}
      <div className={styles.optSection}>
        <h3 className={styles.optSectionTitle}>Optimizaciones activas</h3>
        {active.length === 0 ? (
          <p className={styles.optEmpty}>No hay optimizaciones activas.</p>
        ) : (
          <table className={styles.optTable}>
            <thead>
              <tr>
                <th>ID</th>
                <th>Película</th>
                <th>Perfil</th>
                <th>Estado</th>
                <th>Progreso</th>
              </tr>
            </thead>
            <tbody>
              {active.map((j) => (
                <tr key={j.id}>
                  <td>{j.id}</td>
                  <td>{j.movie_id}</td>
                  <td>{j.profile}</td>
                  <td>{j.status}</td>
                  <td>
                    <div className={styles.dlProgressContainer}>
                      <div
                        className={styles.dlProgressBar}
                        style={{ width: `${j.progress}%` }}
                      />
                    </div>
                    {j.progress}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Historial de optimizaciones */}
      <div className={styles.optSection}>
        <h3 className={styles.optSectionTitle}>Historial reciente</h3>
        {history.length === 0 ? (
          <p className={styles.optEmpty}>Sin historial reciente.</p>
        ) : (
          <table className={styles.optTable}>
            <thead>
              <tr>
                <th>ID</th>
                <th>Película</th>
                <th>Perfil</th>
                <th>Estado</th>
                <th>Progreso</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}>
                  <td>{h.id}</td>
                  <td>{h.movie_id}</td>
                  <td>{h.profile}</td>
                  <td>{h.status}</td>
                  <td>{h.progress}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
