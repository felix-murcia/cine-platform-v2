"use client";

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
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

export function useDownloads() {
  return useQuery({
    queryKey: ['downloads'],
    queryFn: async () => {
      return apiClient.get<TorrentItem[]>(`/downloads/torrents`);
    },
    retry: false,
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
    mutationFn: async (body: { source: string; category: string }) => {
      return apiClient.post(`/downloads/torrents`, body);
    },
    // Estado optimista inmediato (patrón legacy): el POST ya devuelve
    // status: "downloading", así que se muestra al instante sin esperar el GET.
    onMutate: async (body) => {
      await queryClient.cancelQueries({ queryKey: ['downloads'] });
      const previous = queryClient.getQueryData<TorrentItem[]>(['downloads']) ?? [];
      const optimistic: TorrentItem = {
        id: -1, // temporal, se reemplaza con el id real en onSuccess
        name: body.source,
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

export function DownloadsList() {
  const { data: torrents, isLoading, error } = useDownloads();
  const removeTorrent = useRemoveTorrent();
  const stopTorrent = useStopTorrent();
  const startTorrent = useStartTorrent();

  const items = torrents ?? [];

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
                  <button
                    onClick={() => handleToggle(t)}
                    disabled={stopTorrent.isPending || startTorrent.isPending}
                    className="p-2 rounded-lg text-slate-400 hover:text-green-400 hover:bg-green-900/20 transition-colors disabled:opacity-50"
                    aria-label={isTorrentActive(t) ? "Pausar" : "Reanudar"}
                    title={isTorrentActive(t) ? "Pausar" : "Reanudar"}
                  >
                    {isTorrentActive(t) ? "⏸️" : "▶️"}
                  </button>
                  <button
                    onClick={() => handleRemove(t.id)}
                    disabled={removeTorrent.isPending}
                    className="ml-1 p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-900/20 transition-colors disabled:opacity-50"
                    aria-label="Eliminar"
                    title="Eliminar"
                  >
                    🗑️ Eliminar
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
