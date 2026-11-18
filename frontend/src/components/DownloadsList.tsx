"use client";

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { apiClient } from '@/lib/api';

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

interface GpuStatus {
  gpu_available: boolean;
  gpu_name?: string | null;
  success: boolean;
}

interface OptimizeJob {
  id: string;
  status: string;
  profile: string;
  progress: number;
  input_path?: string | null;
  output_path?: string | null;
  result_file_path: string | null;
  error_message: string | null;
  created_at: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export function useDownloads() {
  return useQuery({
    queryKey: ['downloads'],
    queryFn: async () => {
      return apiClient.get<TorrentItem[]>(`/downloads/torrents`);
    },
    retry: false,
  });
}

export function useGpuStatus() {
  return useQuery<GpuStatus>({
    queryKey: ['optimizer-gpu-status'],
    queryFn: async () => {
      return apiClient.get<GpuStatus>(`/optimizer/optimize-torrent/gpu-status`);
    },
    retry: false,
    refetchInterval: 30000,
  });
}

export function useOptimizeTorrent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (body: {
      torrent_id: string;
      profile?: string;
      input_path?: string;
      output_path?: string;
      category?: string;
      filename?: string;
    }) => {
      return apiClient.post<OptimizeJob>(`/optimizer/optimize-torrent`, body);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-jobs'] });
      queryClient.invalidateQueries({ queryKey: ['downloads'] });
      queryClient.invalidateQueries({ queryKey: ['optimization-jobs'] });
    },
  });
}

export function useRemoveTorrent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (torrentId: number) => {
      return apiClient.delete(`/downloads/torrents/${torrentId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['downloads'] });
      queryClient.invalidateQueries({ queryKey: ['optimizer-history-latest'] });
      queryClient.invalidateQueries({ queryKey: ['optimizer-active'] });
      queryClient.invalidateQueries({ queryKey: ['optimization-jobs'] });
    },
  });
}

export function useStopTorrent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (torrentId: number) => {
      return apiClient.post(`/downloads/torrents/${torrentId}/stop`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['downloads'] });
    },
  });
}

export function useStartTorrent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (torrentId: number) => {
      return apiClient.post(`/downloads/torrents/${torrentId}/start`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['downloads'] });
    },
  });
}

export function useAddTorrent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (body: { source?: string; torrent_content?: string; category: string }) => {
      const payload: { source?: string; torrent_content?: string; category: string } = {
        category: body.category,
      };
      if (body.source) payload.source = body.source;
      if (body.torrent_content) payload.torrent_content = body.torrent_content;
      return apiClient.post(`/downloads/torrents`, payload);
    },
    // Estado optimista inmediato (patrón legacy): el POST ya devuelve
    // status: "downloading", así que se muestra al instante sin esperar el GET.
    onMutate: async (body) => {
      await queryClient.cancelQueries({ queryKey: ['downloads'] });
      const previous = queryClient.getQueryData<TorrentItem[]>(['downloads']) ?? [];
      const optimistic: TorrentItem = {
        id: -1, // temporal, se reemplaza con el id real en onSuccess
        name: body.source ?? body.torrent_content ?? "Descarga",
        hash: '',
        status: 'downloading',
        progress: 0,
        size_total: 0,
        size_downloaded: 0,
        rate_download: 0,
        eta: 0,
        category: body.category,
        download_dir: null,
      };
      queryClient.setQueryData<TorrentItem[]>(['downloads'], [...previous, optimistic]);
      return { previous };
    },
    onSuccess: (data: unknown, body, context) => {
      const result = data as { id: number; name: string; hash: string; status?: string; category?: string; download_dir: string | null };
      const previous = context?.previous ?? [];
      const current = queryClient.getQueryData<TorrentItem[]>(['downloads']) ?? [];
      // Sustituir el optimístico (id -1) por el torrent real del servidor.
      const withoutOptimistic = current.filter((t) => t.id !== -1);
      const real: TorrentItem = {
        id: result.id,
        name: result.name,
        hash: result.hash ?? '',
        status: result.status ?? 'downloading',
        progress: 0,
        size_total: 0,
        size_downloaded: 0,
        rate_download: 0,
        eta: 0,
        category: result.category ?? null,
        download_dir: result.download_dir ?? null,
      };
      queryClient.setQueryData<TorrentItem[]>(['downloads'], [...withoutOptimistic, real]);
      queryClient.invalidateQueries({ queryKey: ['downloads'] });
    },
    onError: (_err, _body, context) => {
      queryClient.setQueryData<TorrentItem[]>(['downloads'], context?.previous ?? []);
    },
  });
}

const OPTIMIZE_CATEGORIES = [
  "Películas", "Series", "Documentales", "Animación", "Música", "Libros", "Software",
];

const OPTIMIZE_PROFILES = [
  { value: "balanced", label: "Equilibrado" },
  { value: "fast", label: "Rápido" },
  { value: "high", label: "Alta calidad" },
];

export function DownloadsList() {
  const { data: torrents, isLoading, error } = useDownloads();
  const { data: gpuStatus, isLoading: gpuLoading } = useGpuStatus();
  const optimizeTorrent = useOptimizeTorrent();
  const removeTorrent = useRemoveTorrent();
  const stopTorrent = useStopTorrent();
  const startTorrent = useStartTorrent();

  const items = torrents ?? [];
  const [optimizeModal, setOptimizeModal] = useState<{ open: boolean; torrent: TorrentItem | null }>({
    open: false,
    torrent: null,
  });
  const [optimizeCategory, setOptimizeCategory] = useState<string>(OPTIMIZE_CATEGORIES[0]);
  const [optimizeProfile, setOptimizeProfile] = useState<string>(OPTIMIZE_PROFILES[0].value);
  const [optimizeOutputName, setOptimizeOutputName] = useState<string>('');

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando descargas...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando descargas</p>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">No hay descargas activas</p>
      </div>
    );
  }

  const statusLabel = (s: string): string => {
    switch (s) {
      case "stopped": return "Detenido";
      case "check_wait": return "Esperando verificación";
      case "checking": return "Verificando";
      case "download_wait": return "En cola";
      case "downloading": return "Descargando";
      case "seed_wait": return "Esperando compartir";
      case "seeding": return "Compartiendo";
      case "completed": return "Completado";
      case "failed": return "Fallido";
      default: return s;
    }
  };

  const STATUS_CLASS: Record<string, string> = {
    stopped: "bg-slate-600/20 text-slate-400",
    check_wait: "bg-blue-500/20 text-blue-400",
    checking: "bg-blue-500/20 text-blue-400",
    download_wait: "bg-orange-500/20 text-orange-400",
    downloading: "bg-green-500/20 text-green-400",
    seed_wait: "bg-yellow-500/20 text-yellow-400",
    seeding: "bg-cyan-500/20 text-cyan-400",
    completed: "bg-blue-500/20 text-blue-400",
    pending: "bg-orange-500/20 text-orange-400",
    failed: "bg-red-500/20 text-red-400",
  };

  const handleRemove = async (id: number) => {
    if (!window.confirm(`¿Eliminar la descarga "${id}"?`)) return;
    await removeTorrent.mutateAsync(id);
  };

  const handleToggle = async (t: TorrentItem) => {
    const isActive = t.status === "downloading" || t.status === "seeding";
    if (isActive) {
      await stopTorrent.mutateAsync(t.id);
    } else {
      await startTorrent.mutateAsync(t.id);
    }
  };

  const isTorrentActive = (t: TorrentItem): boolean =>
    t.status === "downloading" || t.status === "seeding";

  const canRemoveTorrent = (t: TorrentItem): boolean => t.status === "stopped";

  // Solo se puede optimizar si la descarga está completada (patrón legacy)
  const isTorrentOptimizable = (t: TorrentItem): boolean =>
    t.status === "seeding" || t.status === "completed" || t.progress >= 99.9;

  const handleOptimize = (t: TorrentItem) => {
    setOptimizeOutputName(t.name.replace(/\.[^/.]+$/, ''));
    setOptimizeCategory(t.category ?? OPTIMIZE_CATEGORIES[0]);
    setOptimizeModal({ open: true, torrent: t });
  };

  const handleStartOptimization = async () => {
    if (!optimizeModal.torrent) return;
    if (!optimizeOutputName.trim()) {
      window.alert('Por favor, ingresa un nombre para el archivo de salida');
      return;
    }
    const outputName = optimizeOutputName.indexOf('.') === -1
      ? optimizeOutputName + '.mp4'
      : optimizeOutputName;
    try {
      await optimizeTorrent.mutateAsync({
        torrent_id: String(optimizeModal.torrent.id),
        profile: optimizeProfile,
        filename: optimizeModal.torrent.name,
      });
      setOptimizeModal({ open: false, torrent: null });
      setOptimizeOutputName('');
      window.alert('Optimización iniciada. Puedes ver el progreso en la pestaña de Optimizaciones.');
    } catch (err) {
      window.alert('Error al iniciar la optimización: ' + (err as Error).message);
    }
  };

  const handleCloseOptimizeModal = () => {
    setOptimizeModal({ open: false, torrent: null });
    setOptimizeOutputName('');
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Descargas Activas</h1>
      <div className="overflow-x-auto">
        <table className="w-full bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg">
          <thead>
            <tr className="border-b border-cine-secondary-20">
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">Título</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">Estado</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">Progreso</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">Tamaño</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">Velocidad</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">ETA</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-cine-secondary-70 uppercase">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-cine-secondary-10">
            {items.map((t) => (
              <tr key={t.id} className="hover:bg-cine-secondary-5 transition">
                <td className="px-4 py-3 text-cine-secondary text-sm">{t.name}</td>
                <td className="px-4 py-3 text-sm">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${STATUS_CLASS[t.status] ?? STATUS_CLASS["failed"]}`}>
                    {statusLabel(t.status)}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm">
                  {t.progress}% ({t.size_downloaded} / {t.size_total})
                </td>
                <td className="px-4 py-3 text-cine-secondary-50 text-xs">{t.size_total} MB</td>
                <td className="px-4 py-3 text-cine-secondary-50 text-xs">{t.rate_download} B/s</td>
                <td className="px-4 py-3 text-cine-secondary-50 text-xs">{t.eta}s</td>
                <td className="px-4 py-3 text-right">
                  {isTorrentOptimizable(t) && (
                    <button
                      onClick={() => handleOptimize(t)}
                      disabled={optimizeTorrent.isPending}
                      className="mb-1 p-2 rounded-lg text-slate-400 hover:text-purple-400 hover:bg-purple-900/20 transition-colors disabled:opacity-50"
                      aria-label="Optimizar"
                      title="Optimizar"
                    >
                      🚀 Optimizar
                    </button>
                  )}
                  <button
                    onClick={() => handleToggle(t)}
                    disabled={stopTorrent.isPending || startTorrent.isPending}
                    className="ml-1 p-2 rounded-lg text-slate-400 hover:text-green-400 hover:bg-green-900/20 transition-colors disabled:opacity-50"
                    aria-label={isTorrentActive(t) ? "Pausar" : "Reanudar"}
                    title={isTorrentActive(t) ? "Pausar" : "Reanudar"}
                  >
                    {isTorrentActive(t) ? "⏸️" : "▶️"}
                  </button>
                  <button
                    onClick={() => handleRemove(t.id)}
                    disabled={removeTorrent.isPending || !canRemoveTorrent(t)}
                    className="ml-1 p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-900/20 transition-colors disabled:opacity-50"
                    aria-label="Eliminar"
                    title={canRemoveTorrent(t) ? "Eliminar" : "Pausa la descarga para eliminarla"}
                  >
                    🗑️ Eliminar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Modal de optimización (patrón legacy) */}
      {optimizeModal.open && optimizeModal.torrent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={handleCloseOptimizeModal}>
          <div className="bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg p-6 w-full max-w-md mx-4 shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold text-cine-secondary">🚀 Optimizar Torrent</h2>
              <button
                onClick={handleCloseOptimizeModal}
                className="text-cine-secondary-70 hover:text-cine-secondary"
              >
                ×
              </button>
            </div>

            <div className="mb-4">
              <p className="text-cine-secondary-70 text-sm"><strong>Archivo original:</strong> {optimizeModal.torrent.name}</p>
              <p className="text-cine-secondary-70 text-sm"><strong>Tamaño:</strong> {optimizeModal.torrent.size_total} MB</p>
              <p className="text-cine-secondary-70 text-sm">
                <strong>GPU:</strong>
                {gpuLoading ? 'Verificando...'
                : gpuStatus?.gpu_available && gpuStatus?.gpu_name
                ? `✅ ${gpuStatus.gpu_name} detectada`
                : gpuStatus?.success === false
                ? '❌ Error verificando GPU'
                : '⚠️ Sin GPU (usando CPU)'}
              </p>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">Categoría:</label>
                <select
                  value={optimizeCategory}
                  onChange={(e) => setOptimizeCategory(e.target.value)}
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                >
                  {OPTIMIZE_CATEGORIES.map((cat) => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">Perfil de optimización:</label>
                <select
                  value={optimizeProfile}
                  onChange={(e) => setOptimizeProfile(e.target.value)}
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                >
                  {OPTIMIZE_PROFILES.map((p) => (
                    <option key={p.value} value={p.value}>{p.label}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">Nombre de salida:</label>
                <input
                  type="text"
                  value={optimizeOutputName}
                  onChange={(e) => setOptimizeOutputName(e.target.value)}
                  placeholder={optimizeModal.torrent.name}
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                />
                <p className="text-[10px] text-cine-secondary-60 mt-1">Se añadirá la extensión .mp4 automáticamente si no la tiene.</p>
              </div>

              <input type="hidden" value={String(optimizeModal.torrent.id)} />
            </div>

            <div className="mt-6 flex gap-2">
              <button
                onClick={handleCloseOptimizeModal}
                className="flex-1 px-4 py-2 bg-cine-secondary-10 hover:bg-cine-secondary-20 rounded text-cine-secondary-70 text-sm font-medium transition-colors"
              >
                Cancelar
              </button>
              <button
                onClick={handleStartOptimization}
                disabled={optimizeTorrent.isPending || !optimizeOutputName.trim()}
                className="flex-1 px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 rounded text-white text-sm font-medium transition-colors"
              >
                {optimizeTorrent.isPending ? 'Iniciando...' : '🚀 Iniciar Optimización'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
