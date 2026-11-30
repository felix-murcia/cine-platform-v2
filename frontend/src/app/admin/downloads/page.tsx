"use client";

import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { useAddTorrent, useStopTorrent, useStartTorrent, useRemoveTorrent, useOptimizeTorrent, useGpuStatus } from "@/components/DownloadsList";
import { Search, Download, Sparkles, RefreshCw, History, Loader2, Plus, Play, Trash2, Check, X, Music, AlertTriangle, Pause, Rocket } from "lucide-react";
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
  filename: string | null;
  status: string;
  profile: string;
  progress: number;
  input_path?: string | null;
  output_path?: string | null;
  result_file_path?: string | null;
  error_message?: string | null;
  eta?: number | null;
  created_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
}

interface OptimizationHistoryEntry {
  id: string;
  job_id?: string | null;
  torrent_id?: string | null;
  torrent_name?: string | null;
  movie_name?: string | null;
  category?: string | null;
  input_file?: string | null;
  output_file?: string | null;
  output_filename?: string | null;
  profile?: string | null;
  optimization_start?: string | null;
  optimization_end?: string | null;
  optimization_duration_seconds?: number | null;
  status?: string | null;
  error_message?: string | null;
  file_size_bytes?: number | null;
  original_size_bytes?: number | null;
  compression_ratio?: number | null;
  created_at?: string | null;
}

interface CatalogMovie {
  id: string;
  title: string;
  year?: number | null;
  path?: string | null;
  genre?: string | null;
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
  is_spain_spanish: boolean;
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

function useOptimizationHistory() {
  return useQuery({
    queryKey: ["optimizer-history"],
    queryFn: async () => {
      const data = await apiClient.get<OptimizationHistoryEntry[]>(
        "/optimization-history/",
      );
      return Array.isArray(data) ? data : [];
    },
    retry: false,
  });
}

function useSyncMovies() {
  return useQuery({
    queryKey: ["catalog-sync-movies"],
    queryFn: async () => {
      const data = await apiClient.get<{ items?: CatalogMovie[] }>(
        "/catalog/movies/filter?limit=100",
      );
      return data?.items ?? [];
    },
    retry: false,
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
const handleUpload = () => alert("Archivo .torrent añadido - pendiente");

export default function DownloadsPage() {
  const [activeTab, setActiveTab] = useState<"search" | "downloads" | "optimizations" | "sync" | "history">("search");
  const [searchMode, setSearchMode] = useState<"search" | "url" | "upload">("search");
  const [query, setQuery] = useState("");
  const [torrentUrl, setTorrentUrl] = useState("");
  const [fileName, setFileName] = useState("");
  const [category, setCategory] = useState("");
  const [spanishOnly, setSpanishOnly] = useState(false);
  const [status, setStatus] = useState<{ type: "loading" | "error" | "success"; text: string } | null>(null);
  const [downloadStatus, setDownloadStatus] = useState<{ type: "loading" | "error" | "success"; text: string } | null>(null);
  // El aviso flotante se retira solo; mientras se inicia la descarga permanece.
  useEffect(() => {
    if (!downloadStatus || downloadStatus.type === "loading") return;
    const timer = setTimeout(() => setDownloadStatus(null), 5000);
    return () => clearTimeout(timer);
  }, [downloadStatus]);
  const [optimizeModal, setOptimizeModal] = useState<{ open: boolean; torrent: TorrentItem | null }>({ open: false, torrent: null });
  const [optimizeCategory, setOptimizeCategory] = useState<string>("");
  const [optimizeCategories, setOptimizeCategories] = useState<{ value: string; label: string }[]>([]);
  const [optimizeProfile, setOptimizeProfile] = useState<string>("balanced");
  const [optimizeOutputName, setOptimizeOutputName] = useState<string>("");
  const [optimizeNotification, setOptimizeNotification] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [optimizeFileModalOpen, setOptimizeFileModalOpen] = useState(false);
  const [optimizeFileInput, setOptimizeFileInput] = useState("");
  const [optimizeFileOutput, setOptimizeFileOutput] = useState("");
  const [optimizeFileProfile, setOptimizeFileProfile] = useState<string>("balanced");
  const [syncNotification, setSyncNotification] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [syncQuery, setSyncQuery] = useState("");
  const [syncPage, setSyncPage] = useState(1);
  const [syncingMovieId, setSyncingMovieId] = useState<string | null>(null);
  const [syncedMovieIds, setSyncedMovieIds] = useState<Set<string>>(new Set());
  const [torrentFile, setTorrentFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isStartingOptimization, setIsStartingOptimization] = useState(false);
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [currentPage, setCurrentPage] = useState(1);
  const resultsPerPage = 20;

  const filteredResults = spanishOnly
    ? results.filter((r) => r.is_spain_spanish)
    : results;

  const totalPages = Math.max(1, Math.ceil(filteredResults.length / resultsPerPage));
  const currentResults = filteredResults.slice(
    (currentPage - 1) * resultsPerPage,
    currentPage * resultsPerPage,
  );

  const prevPage = () => { if (currentPage > 1) setCurrentPage(currentPage - 1); };
  const nextPage = () => { if (currentPage < totalPages) setCurrentPage(currentPage + 1); };

  const { data: torrents, isLoading: downloadsLoading, error: downloadsError, refetch: refetchDownloads } = useDownloads();
  const { data: jobs, isLoading: jobsLoading, error: jobsError, refetch: refetchJobs } = useOptimizationJobs();
  const { data: history = [], isLoading: historyLoading, error: historyError, refetch: refetchHistory } = useOptimizationHistory();
  const { data: syncMovies = [], isLoading: syncLoading } = useSyncMovies();

  const filteredSyncMovies = syncMovies.filter(
    (m) => !syncQuery.trim() || (m.title || "").toLowerCase().includes(syncQuery.trim().toLowerCase()),
  );
  const syncResultsPerPage = 20;
  const syncTotalPages = Math.max(1, Math.ceil(filteredSyncMovies.length / syncResultsPerPage));
  const paginatedSyncMovies = filteredSyncMovies.slice(
    (syncPage - 1) * syncResultsPerPage,
    syncPage * syncResultsPerPage,
  );

  useEffect(() => {
    setSyncPage(1);
  }, [syncQuery]);
  const queryClient = useQueryClient();
  const addTorrent = useAddTorrent();
  const stopTorrent = useStopTorrent();
  const startTorrent = useStartTorrent();
  const removeTorrent = useRemoveTorrent();
  const optimizeTorrent = useOptimizeTorrent();
  const { data: gpuStatus, isLoading: gpuLoading, refetch: refetchGpu } = useGpuStatus();

  const performSearch = async () => {
    const term = query.trim();
    if (!term) { setStatus({ type: "error", text: "Introduce un título para buscar." }); return; }
    setStatus({ type: "loading", text: `Buscando «${term}»...` });
    setCurrentPage(1);
    try {
      const data = await apiClient.post<SearchResultItem[]>("/search/torrents", { query: term, limit: 100 });
      const items = Array.isArray(data) ? data : [];
      setResults(items);
      const matchesSpanish = spanishOnly ? items.filter((r) => r.is_spain_spanish).length : items.length;
      setStatus({ type: "success", text: `${matchesSpanish} resultado(s) encontrado(s).` });
    } catch {
      setStatus({ type: "error", text: "No se pudieron obtener los resultados de búsqueda." });
    }
  };

  const toggleSpanishOnly = (checked: boolean) => {
    setSpanishOnly(checked);
    setCurrentPage(1);
    if (results.length === 0) return;
    const visible = checked ? results.filter((r) => r.is_spain_spanish).length : results.length;
    setStatus({ type: "success", text: `${visible} resultado(s) encontrado(s).` });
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

  const handleDirectUrl = async () => {
    const url = torrentUrl.trim();
    if (!url) {
      setDownloadStatus({ type: "error", text: "Por favor, introduce una URL de torrent" });
      return;
    }
    if (!url.startsWith("magnet:") && !url.startsWith("http")) {
      setDownloadStatus({ type: "error", text: "La URL debe ser magnet: o http(s)://" });
      return;
    }
    setDownloadStatus({ type: "loading", text: "Iniciando descarga..." });
    try {
      await addTorrent.mutateAsync({
        source: url,
        category: DOWNLOAD_CATEGORY_DEFAULT,
      });
      setDownloadStatus({ type: "success", text: "Descarga iniciada correctamente" });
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

  const handleUpload = async () => {
    if (!torrentFile) {
      setDownloadStatus({ type: "error", text: "Por favor selecciona un archivo .torrent" });
      return;
    }
    setDownloadStatus({ type: "loading", text: `Enviando .torrent: ${torrentFile.name}...` });
    try {
      const buf = await torrentFile.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let bin = "";
      for (let i = 0; i < bytes.byteLength; i++) {
        bin += String.fromCharCode(bytes[i]);
      }
      const torrentContent = btoa(bin);
      await addTorrent.mutateAsync({
        torrent_content: torrentContent,
        category: DOWNLOAD_CATEGORY_DEFAULT,
      });
      setDownloadStatus({ type: "success", text: `Descarga iniciada: ${torrentFile.name}` });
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

  const isTorrentActive = (t: TorrentItem): boolean =>
    t.status === "downloading" || t.status === "seeding";

  const canRemoveTorrent = (t: TorrentItem): boolean => t.status === "stopped";

  // Solo se puede optimizar si la descarga está completada (patrón legacy)
  const isTorrentOptimizable = (t: TorrentItem): boolean =>
    t.status === "seeding" || t.status === "completed" || t.progress >= 99.9;

  const handleRemove = async (id: number) => {
    setDownloadStatus({ type: "loading", text: "Eliminando descarga y sus restos..." });
    try {
      const summary = (await removeTorrent.mutateAsync(id)) as
        | { files_removed?: number; jobs_removed?: number }
        | undefined;
      setDownloadStatus({
        type: "success",
        text: `Descarga eliminada: ${summary?.jobs_removed ?? 0} trabajos de optimización y ${summary?.files_removed ?? 0} archivos.`,
      });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history-latest"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-active"] });
    } catch (e) {
      const { message } = classifyApiError(e);
      setDownloadStatus({
        type: "error",
        text: `No se pudo eliminar la descarga: ${message}`,
      });
    }
  };

  const handleToggle = async (t: TorrentItem) => {
    if (isTorrentActive(t)) {
      await stopTorrent.mutateAsync(t.id);
    } else {
      await startTorrent.mutateAsync(t.id);
    }
  };

  const categoryLabel = (value: string): string => {
    const special: Record<string, string> = {
      action: "Acción",
      comedia: "Comedia",
      crimen: "Crimen",
      drama: "Drama",
      sci_fi: "Ciencia Ficción",
      suspense: "Suspense",
      terror: "Terror",
      thriller: "Thriller",
      western: "Western",
    };
    if (special[value]) return special[value];
    return value
      .split("_")
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(" ");
  };

  const fetchCategories = async () => {
    try {
      const data = await apiClient.get<{ name: string; path: string }[]>(
        "/downloads/categories"
      );
      const cats = Array.isArray(data) ? data : [];
      setOptimizeCategories(
        cats.map((c) => ({ value: c.name, label: categoryLabel(c.name) }))
      );
      if (cats.length > 0 && !optimizeCategory) {
        setOptimizeCategory(cats[0].name);
      }
    } catch {
      setOptimizeCategories([]);
    }
  };

  const handleOptimize = async (t: TorrentItem) => {
    // Limpiar notificación previa al abrir el modal
    setOptimizeNotification(null);
    // Consultar estado de la GPU al abrir el modal (patrón legacy: checkGpuStatus en showOptimizeModal)
    try {
      await refetchGpu();
    } catch {
      // Si falla la consulta, se muestra el último estado conocido o "Sin GPU"
    }
    // Cargar categorías del filesystem al abrir el modal (patrón legacy: loadCategories en showOptimizeModal)
    await fetchCategories();
    setOptimizeOutputName(t.name.replace(/\.[^/.]+$/, ""));
    setOptimizeCategory(optimizeCategories.length > 0 ? optimizeCategories[0].value : "");
    setOptimizeModal({ open: true, torrent: t });
  };

  const handleOptimizeFromOptimizationsTab = async () => {
    const candidates = (torrents ?? []).filter(isTorrentOptimizable);
    const target = candidates[candidates.length - 1];
    if (target) {
      await handleOptimize(target);
      return;
    }
    // Sin descargas optimizables: abrir modal de optimización de archivo
    // con el mismo patrón legacy (GPU + rutas entrada/salida).
    setOptimizeNotification(null);
    try {
      await refetchGpu();
    } catch {
      // Si falla la consulta, se muestra el último estado conocido o "Sin GPU"
    }
    setOptimizeFileInput("");
    setOptimizeFileOutput("");
    setOptimizeFileProfile("balanced");
    setOptimizeFileModalOpen(true);
  };

  const handleCloseFileOptimizeModal = () => {
    setOptimizeFileModalOpen(false);
  };

  const handleStartFileOptimization = async () => {
    if (!optimizeFileInput.trim()) {
      setOptimizeNotification({ type: "error", text: "Ingresa la ruta del archivo de entrada." });
      return;
    }
    if (!optimizeFileOutput.trim()) {
      setOptimizeNotification({ type: "error", text: "Ingresa la ruta del archivo de salida." });
      return;
    }
    setIsStartingOptimization(true);
    try {
      await apiClient.post("/optimizer/optimize-torrent/file", { file_path: optimizeFileInput.trim(), profile: optimizeFileProfile });
      setOptimizeFileModalOpen(false);
      setIsStartingOptimization(false);
      setOptimizeNotification({
        type: "success",
        text: "⚡ Optimización iniciada. El progreso aparece en la pestaña Optimizaciones.",
      });
      setActiveTab("optimizations");
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      // Limpiar notificación tras 5 segundos
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setIsStartingOptimization(false);
      setOptimizeNotification({
        type: "error",
        text: "Error al iniciar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleStartOptimization = async () => {
    if (!optimizeModal.torrent) return;
    if (!optimizeCategory) {
      setOptimizeNotification({ type: "error", text: "Selecciona una categoría antes de iniciar." });
      return;
    }
    if (!optimizeOutputName.trim()) {
      setOptimizeNotification({ type: "error", text: "Ingresa un nombre para el archivo de salida." });
      return;
    }
    setIsStartingOptimization(true);
    // El nombre final lo compone el backend: aplica la convención de nombres
    // del optimizador y añade el sufijo "-optimized". El frontend solo envía
    // el nombre editable tal cual.
    const outputName = optimizeOutputName.trim();
    const torrent = optimizeModal.torrent;
    // El backend resuelve el fichero de video real vía Transmission a partir de
    // torrent_id. No se envía input_path: download_dir es un directorio.
    // output_path se compone en el backend bajo MOVIES_FOLDER/<categoría>/,
    // nunca junto al fuente en /downloads. Se envía solo el nombre de salida.
    try {
      await optimizeTorrent.mutateAsync({
        torrent_id: String(torrent.id),
        profile: optimizeProfile,
        output_path: outputName,
        category: optimizeCategory,
        filename: torrent.name,
      });
      // Patrón legacy: cerrar modal, notificar, cambiar a pestaña Optimizaciones
      setOptimizeModal({ open: false, torrent: null });
      setOptimizeOutputName("");
      setIsStartingOptimization(false);
      setOptimizeNotification({
        type: "success",
        text: "⚡ Optimización iniciada. El progreso aparece en la pestaña Optimizaciones.",
      });
      setActiveTab("optimizations");
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      // Limpiar notificación tras 5 segundos
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setIsStartingOptimization(false);
      setOptimizeNotification({
        type: "error",
        text: "Error al iniciar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleCloseOptimizeModal = () => {
    setOptimizeModal({ open: false, torrent: null });
    setOptimizeOutputName("");
    setOptimizeNotification(null);
  };

  const handleCancelJob = async (jobId: string) => {
    try {
      await apiClient.post(`/optimizer/cancel/${jobId}`);
      setOptimizeNotification({
        type: "success",
        text: "Optimización cancelada correctamente.",
      });
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setOptimizeNotification({
        type: "error",
        text: "Error al cancelar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleSyncSubtitles = async (movieId: string) => {
    setSyncNotification(null);
    setSyncingMovieId(movieId);
    try {
      const result = await apiClient.post<{ success: boolean }>(
        "/admin/subtitles/auto-sync",
        { movie_id: movieId },
      );
      if (result?.success) {
        setSyncNotification({ type: "success", text: "Subtítulos sincronizados correctamente." });
        setSyncedMovieIds((prev) => new Set(prev).add(movieId));
      } else {
        setSyncNotification({ type: "error", text: "No se pudo sincronizar los subtítulos." });
      }
    } catch (err) {
      setSyncNotification({
        type: "error",
        text: "Error al sincronizar los subtítulos: " + (err as Error).message,
      });
    } finally {
      setSyncingMovieId(null);
    }
  };

  const handleCloseJob = async (jobId: string) => {
    try {
      await apiClient.post(`/optimizer/jobs/${jobId}/close`);
      setOptimizeNotification({
        type: "success",
        text: "Optimización cerrada: historial actualizado y rastros eliminados.",
      });
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history-latest"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-active"] });
      queryClient.invalidateQueries({ queryKey: ["downloads"] });
      // Tras cerrar una optimización completada, el catálogo debe refrescarse
      // para añadir la película optimizada como nueva entrada.
      queryClient.invalidateQueries({ queryKey: ["catalog-sync-movies"] });
      await apiClient.post("/admin/sync");
      queryClient.invalidateQueries({ queryKey: ["movies"] });
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setOptimizeNotification({
        type: "error",
        text: "Error al cerrar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleResumeJob = async (jobId: string) => {
    try {
      await apiClient.post(`/optimizer/resume/${jobId}`);
      setOptimizeNotification({
        type: "success",
        text: "Optimización reanudada.",
      });
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setOptimizeNotification({
        type: "error",
        text: "Error al reanudar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleDeleteJob = async (jobId: string) => {
    try {
      await apiClient.post(`/optimizer/jobs/${jobId}/close`);
      setOptimizeNotification({
        type: "success",
        text: "Optimización cerrada y rastros eliminados.",
      });
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history-latest"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-history"] });
      queryClient.invalidateQueries({ queryKey: ["optimizer-active"] });
      queryClient.invalidateQueries({ queryKey: ["downloads"] });
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setOptimizeNotification({
        type: "error",
        text: "Error al eliminar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  const handleRetryJob = async (jobId: string, job?: any) => {
    // Con torrent de origen, abrir el modal con sus datos
    if (job?.torrent_id) {
      setOptimizeNotification(null);
      await fetchCategories();
      // Extraer nombre editable del output_path (quitar categoría y -optimized.mp4)
      let editableName = job.filename?.replace(/\.[^/.]+$/, "") || "";
      if (job.output_path) {
        const base = job.output_path.split("/").pop() || "";
        editableName = base.replace(/-optimized\.mp4$/, "");
      }
      setOptimizeOutputName(editableName);
      setOptimizeCategory(job.category || (optimizeCategories.length > 0 ? optimizeCategories[0].value : ""));
      setOptimizeProfile(job.profile || "balanced");
      // Necesitamos el torrent_id para re-enviar. Buscar en jobs de Transmission si hace falta
      // Por ahora usamos el torrent_id guardado en el job si existe
      setOptimizeModal({ open: true, torrent: { id: job.torrent_id, name: job.filename } as any });
      setActiveTab("search"); // Cambiar a pestaña de búsqueda donde está el modal
      return;
    }
    // Fallback: reintento automático vía API (para jobs en error/queued)
    try {
      await apiClient.post(`/optimizer/retry/${jobId}`);
      setOptimizeNotification({
        type: "success",
        text: "Reintento de optimización iniciado.",
      });
      queryClient.invalidateQueries({ queryKey: ["optimization-jobs"] });
      setTimeout(() => setOptimizeNotification(null), 5000);
    } catch (err) {
      setOptimizeNotification({
        type: "error",
        text: "Error al reintentar la optimización: " + (err as Error).message,
      });
      setTimeout(() => setOptimizeNotification(null), 5000);
    }
  };

  // Formatea segundos a HH:MM:SS para el ETA
  const formatTime = (seconds: number | null | undefined): string => {
    if (!seconds && seconds !== 0) return "--:--:--";
    if (seconds < 0) return "00:00:00";
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    return `${h.toString().padStart(2, "0")}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  };

  const sizeGB = (bytes: number): string => (bytes / 1024 / 1024 / 1024).toFixed(1) + " GB";
  const speedStr = (bps: number): string => {
    if (bps < 1024) return bps + " B/s";
    if (bps < 1024 * 1024) return (bps / 1024).toFixed(1) + " KB/s";
    return (bps / 1024 / 1024).toFixed(1) + " MB/s";
  };

  // Formatea segundos a HH:MM:SS (patrón legacy de tiempo restante)
  const formatEta = (seconds: number): string => {
    if (!seconds && seconds !== 0) return "--:--:--";
    if (seconds < 0) return "00:00:00";
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    return `${h.toString().padStart(2, "0")}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  };

  const HISTORY_STATUS_META: Record<string, { label: string; className: string }> = {
    completed: { label: "Completado", className: styles.badgeOk },
    error: { label: "Error", className: styles.badgeFail },
    failed: { label: "Error", className: styles.badgeFail },
    cancelled: { label: "Cancelado", className: styles.badgeWarn },
    pending: { label: "Pendiente", className: styles.badgeWarn },
  };

  const historyStatusMeta = (status?: string | null): { label: string; className: string } => {
    const key = status || "pending";
    return HISTORY_STATUS_META[key] || { label: status || "Pendiente", className: styles.badgeWarn };
  };

  const formatHistoryDate = (value?: string | null): string | null => {
    if (!value) return null;
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return null;
    const date = d.toLocaleDateString("es-ES", { day: "2-digit", month: "2-digit", year: "numeric" });
    const time = d.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
    return `${date} ${time}`;
  };

  /** Pares etiqueta/valor de una entrada; los datos que faltan se omiten. */
  const historyMetaItems = (h: OptimizationHistoryEntry): [string, string][] => {
    const original = h.original_size_bytes;
    const optimized = h.file_size_bytes;
    const items: [string, string | null | undefined | false | 0][] = [
      ["Categoría", h.category],
      ["Fecha", formatHistoryDate(h.created_at)],
      ["Duración", h.optimization_duration_seconds && formatTime(h.optimization_duration_seconds)],
      ["Reducción", h.compression_ratio && `${h.compression_ratio.toFixed(1)}% menos`],
      ["Tamaño", original && optimized && `${sizeGB(original)} → ${sizeGB(optimized)}`],
    ];
    return items.filter((item): item is [string, string] => Boolean(item[1]));
  };

  return (
    <div className={styles.downloadsPage}>
      {/* Page topbar */}
      <div className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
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
              <div className={styles.searchField}>
                <Search size={18} aria-hidden="true" />
                <input
                  type="search"
                  className={styles.searchInput}
                  placeholder="Buscar película (ej: The Matrix 1999)..."
                  aria-label="Título a buscar"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter") performSearch(); }}
                />
              </div>
              <button className={styles.searchButton} onClick={performSearch} aria-label="Buscar">
                <Search size={18} aria-hidden="true" className={styles.searchButtonIcon} />
                <span className={styles.searchButtonText}>Buscar</span>
              </button>
            </div>
          )}

          {searchMode === "url" && (
            <div className={styles.searchInputGroup}>
              <input
                type="text"
                className={`${styles.searchInput} ${styles.searchField}`}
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
                  ref={fileInputRef}
                  type="file"
                  accept=".torrent"
                  style={{ display: "none" }}
                  onChange={(e) => {
                    const f = e.target.files?.[0] ?? null;
                    setTorrentFile(f);
                    setFileName(f?.name ?? "");
                  }}
                />
                <span
                  className={styles.torrentFilePlaceholder}
                  style={torrentFile ? { color: "var(--a-text-1)", fontStyle: "normal" } : undefined}
                >
                  {torrentFile?.name || "Ningún archivo seleccionado"}
                </span>
                <button className={styles.fileButton} type="button" onClick={() => fileInputRef.current?.click()}>Elegir archivo</button>
              </label>
              <button className={styles.searchButton} type="button" onClick={handleUpload}>Enviar</button>
            </div>
          )}

          <div className={styles.categorySelector}>
            <label className={styles.filterToggle}>
              <input
                type="checkbox"
                checked={spanishOnly}
                onChange={(e) => toggleSpanishOnly(e.target.checked)}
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
              role="status"
              className={`${styles.downloadToast} ${
                downloadStatus.type === "loading"
                  ? `${styles.searchStatus} ${styles.searchStatusLoading}`
                  : downloadStatus.type === "success"
                  ? `${styles.searchStatus} ${styles.searchStatusSuccess}`
                  : `${styles.searchStatus} ${styles.searchStatusError}`
              }`}
            >
              {downloadStatus.text}
            </div>
          )}

          {/* Tabla de resultados con paginación */}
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
                  {currentResults.map((r) => (
                    <tr key={r.guid}>
                      <td>{r.title}</td>
                      <td data-label="Indexer">{r.indexer}</td>
                      <td data-label="Seeders">{r.seeders}</td>
                      <td data-label="Leechers">{r.leechers}</td>
                      <td data-label="Tamaño">{sizeGB(r.size)}</td>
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
          <div className={styles.optToolbar}>
            <h2 className={styles.cardHeaderTitle}>Descargas Activas</h2>
            <button className={styles.optBtn} onClick={() => { void refetchDownloads(); }}>
              <RefreshCw size={16} aria-hidden="true" />
              Actualizar
            </button>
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
                        <span>{sizeGB(t.size_total)}</span>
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
                        <span>{formatEta(t.eta)}</span>
                      </div>
                    </div>
                    <div className={styles.dlActions}>
                      {isTorrentOptimizable(t) && (
                        <button
                          className={`${styles.optBtn} ${styles.optBtnPrimary}`}
                          onClick={() => handleOptimize(t)}
                          disabled={optimizeTorrent.isPending}
                        >
                          <Rocket size={16} aria-hidden="true" />
                          Optimizar
                        </button>
                      )}
                      <button
                        className={`${styles.optBtn} ${isTorrentActive(t) ? "" : styles.optBtnWarn}`}
                        onClick={() => handleToggle(t)}
                        disabled={stopTorrent.isPending || startTorrent.isPending}
                      >
                        {isTorrentActive(t) ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
                        {isTorrentActive(t) ? "Pausar" : "Reanudar"}
                      </button>
                      <button
                        className={`${styles.optBtn} ${styles.optBtnDanger}`}
                        onClick={() => handleRemove(t.id)}
                        disabled={removeTorrent.isPending || !canRemoveTorrent(t)}
                      >
                        <Trash2 size={16} aria-hidden="true" />
                        Eliminar
                      </button>
                    </div>
                    {!canRemoveTorrent(t) && (
                      <p className={styles.dlRemoveHint}>Pausa la descarga para eliminarla</p>
                    )}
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
          <div className={styles.optToolbar}>
            <h2 className={styles.cardHeaderTitle}>Optimizaciones Activas</h2>
            <button className={styles.optBtn} onClick={() => { void refetchJobs(); }}>
              <RefreshCw size={16} aria-hidden="true" />
              Actualizar
            </button>
            <button
              className={`${styles.optBtn} ${styles.optBtnPrimary}`}
              onClick={() => { void handleOptimizeFromOptimizationsTab(); }}
            >
              <Plus size={16} aria-hidden="true" />
              Optimizar archivo
            </button>
          </div>
          {optimizeNotification && (
            <div
              className={
                styles.searchStatus +
                " " +
                (optimizeNotification.type === "success"
                  ? styles.searchStatusSuccess
                  : styles.searchStatusError)
              }
            >
              {optimizeNotification.text}
            </div>
          )}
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
            <div className={styles.dlOptimizationList}>
              {jobs!.map((j) => {
                const isRunning = j.status === "queued" || j.status === "started" || j.status === "running";
                const isCompleted = j.status === "completed";
                const isError = j.status === "error" || j.status === "failed";
                const isCancelled = j.status === "cancelled";
                const statusClass = isRunning
                  ? styles.dlOptStatusRunning
                  : isCompleted
                  ? styles.dlOptStatusCompleted
                  : isError
                  ? styles.dlOptStatusError
                  : isCancelled
                  ? styles.dlOptStatusCancelled
                  : styles.dlOptStatusPending;
                const statusText =
                  isRunning && j.progress > 0
                    ? `⚡ ${j.progress.toFixed(1)}%`
                    : isCompleted
                    ? "✅ Completado"
                    : isError
                    ? "❌ Error"
                    : isCancelled
                    ? "⏹ Cancelado"
                    : statusLabel(j.status);
                const inputName = j.filename || j.movie_id.split("/").pop() || "Optimización";
                const outputName = j.result_file_path ? j.result_file_path.split("/").pop() : null;

                return (
                  <div key={j.id} className={styles.dlOptimizationCard}>
                    <div className={styles.dlOptHeader}>
                      <span className={styles.dlOptTitle}>{inputName}</span>
                      <span className={`${styles.dlOptStatus} ${statusClass}`}>{statusText}</span>
                    </div>
                    <div className={styles.dlOptMeta}>
                      <span className={styles.dlOptMetaItem}>
                        📋 {j.profile}
                      </span>
                      <span className={styles.dlOptMetaItem}>
                        ⏱️ {formatTime(j.eta)}
                      </span>
                      {outputName && (
                        <span className={styles.dlOptMetaItem}>
                          📁 {outputName}
                        </span>
                      )}
                    </div>
                    {j.error_message && (
                      <div className={styles.dlOptError}>
                        ⚠️ {j.error_message}
                      </div>
                    )}
                    <div className={styles.dlOptProgress}>
                      <div className={styles.dlOptProgressContainer}>
                        <div
                          className={styles.dlOptProgressBar}
                          style={{ width: `${j.progress}%` }}
                        />
                      </div>
                      <div className={styles.dlOptProgressLabel}>
                        <span>{j.progress.toFixed(1)}%</span>
                      </div>
                    </div>
                    <div className={styles.optActions}>
                      {isCancelled ? (
                        <>
                          <button
                            onClick={() => handleResumeJob(String(j.id))}
                            disabled={false}
                            className={`${styles.optBtn} ${styles.optBtnOk}`}
                            title="Reanudar optimización con los mismos datos"
                            aria-label="Reanudar optimización"
                          >
                            <Play size={16} aria-hidden="true" />
                            Reanudar
                          </button>
                          <button
                            onClick={() => handleDeleteJob(String(j.id))}
                            disabled={false}
                            className={`${styles.optBtn} ${styles.optBtnDanger}`}
                            title="Eliminar optimización"
                            aria-label="Eliminar optimización"
                          >
                            <Trash2 size={16} aria-hidden="true" />
                            Eliminar
                          </button>
                        </>
                      ) : isError ? (
                        <button
                          onClick={() => handleRetryJob(String(j.id), j)}
                          disabled={false}
                          className={`${styles.optBtn} ${styles.optBtnDanger}`}
                          title="Reintentar optimización"
                          aria-label="Reintentar optimización"
                        >
                          <RefreshCw size={16} aria-hidden="true" />
                          Reintentar
                        </button>
                      ) : isCompleted ? (
                        <button
                          onClick={() => handleCloseJob(String(j.id))}
                          disabled={false}
                          className={`${styles.optBtn} ${styles.optBtnOk}`}
                          title="Cerrar y eliminar del historial"
                          aria-label="Cerrar y eliminar del historial"
                        >
                          <Check size={16} aria-hidden="true" />
                          Cerrar
                        </button>
                      ) : (
                        <button
                          onClick={() => handleCancelJob(String(j.id))}
                          disabled={false}
                          className={`${styles.optBtn} ${styles.optBtnDanger}`}
                          title="Cancelar optimización"
                          aria-label="Cancelar optimización"
                        >
                          <X size={16} aria-hidden="true" />
                          Cancelar
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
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
          <h2 className={`${styles.cardHeaderTitle} ${styles.syncTitle}`}>Sincronizador Automático de Subtítulos</h2>
          <div className={styles.syncToolbar}>
            <div className={styles.searchField}>
              <Search size={18} aria-hidden="true" />
              <input
                type="search"
                placeholder="Buscar película..."
                aria-label="Buscar película"
                className={styles.searchInput}
                value={syncQuery}
                onChange={(e) => setSyncQuery(e.target.value)}
              />
            </div>
            <button
              className={styles.optBtn}
              onClick={() => queryClient.invalidateQueries({ queryKey: ["catalog-sync-movies"] })}
            >
              <RefreshCw size={16} aria-hidden="true" />
              Actualizar
            </button>
          </div>
          {syncNotification && (
            <div
              className={
                styles.searchStatus +
                " " +
                (syncNotification.type === "success"
                  ? styles.searchStatusSuccess
                  : styles.searchStatusError)
              }
            >
              {syncNotification.text}
            </div>
          )}
          {syncLoading ? (
            <div className={styles.dlEmptyState}>
              <h3>Cargando películas...</h3>
            </div>
          ) : filteredSyncMovies.length === 0 ? (
            <div className={styles.dlEmptyState} id="no-sync-movies">
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
                <line x1="16" y1="13" x2="8" y2="13" />
                <line x1="16" y1="17" x2="8" y2="17" />
                <polyline points="10 9 9 9 8 9" />
              </svg>
              <h3>No se encontraron películas</h3>
              <p>No se encontraron películas con ese nombre.</p>
            </div>
          ) : (
            <div className={styles.historyList} id="sync-list">
              {paginatedSyncMovies.map((m) => (
                <div key={m.id} className={styles.historyRow}>
                  <div className={styles.historyRowTop}>
                    <span className={styles.historyRowTitle} title={m.title}>
                      {m.title} {m.year ? `(${m.year})` : ""}
                    </span>
                  </div>
                  <div className={styles.syncRowAction}>
                    <button
                      className={`${styles.optBtn} ${styles.optBtnOk}`}
                      onClick={() => handleSyncSubtitles(m.id)}
                      disabled={syncLoading || syncingMovieId !== null}
                    >
                      {syncingMovieId === m.id ? (
                        <Loader2 size={16} className={styles.dlBtnSpin} aria-label="Sincronizando" />
                      ) : syncedMovieIds.has(m.id) ? (
                        <Check size={16} aria-label="Sincronizado" />
                      ) : (
                        <Music size={16} aria-hidden="true" />
                      )}
                      Sincronizar Subtítulos
                    </button>
                  </div>
                  {m.path && (
                    <div className={styles.historyRowMeta}>
                      <span className={styles.hMetaItem}>{m.path}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {syncTotalPages > 1 && (
            <div className={styles.searchPagination}>
              <span>{syncPage} de {syncTotalPages}</span>
              <div className={styles.searchPaginationControls}>
                <button
                  className={styles.searchPaginationBtn}
                  onClick={() => setSyncPage((p) => Math.max(1, p - 1))}
                  disabled={syncPage === 1}
                >
                  Anterior
                </button>
                <button
                  className={styles.searchPaginationBtn}
                  onClick={() => setSyncPage((p) => Math.min(syncTotalPages, p + 1))}
                  disabled={syncPage === syncTotalPages}
                >
                  Siguiente
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB: HISTORIAL */}
      {activeTab === "history" && (
        <div className={`${styles.dlTabContent} ${styles.dlTabContentActive}`}>
          <div className={styles.optToolbar}>
            <h2 className={styles.cardHeaderTitle}>Historial</h2>
            <button className={styles.optBtn} onClick={() => { void refetchHistory(); }}>
              <RefreshCw size={16} aria-hidden="true" />
              Actualizar
            </button>
          </div>
          {historyLoading ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <h3>Cargando historial...</h3>
            </div>
          ) : historyError ? (
            <div className={styles.dlEmptyState}>
              <svg className={styles.dlEmptyIcon} width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              <h3>Error cargando historial</h3>
              <p>No se pudo obtener el historial de optimizaciones.</p>
            </div>
          ) : history.length === 0 ? (
            <div className={styles.dlEmptyState} id="no-history">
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
          ) : (
            <div className={styles.dlOptimizationList} id="history-list">
              {history.map((h) => {
                const statusMeta = historyStatusMeta(h.status);
                return (
                  <div key={h.id} className={styles.dlOptimizationCard}>
                    <div className={`${styles.dlOptHeader} ${styles.historyHeader}`}>
                      <span className={styles.dlOptTitle}>{h.torrent_name || h.movie_name || "Optimización"}</span>
                      <span className={`${styles.dlOptStatus} ${statusMeta.className}`}>{statusMeta.label}</span>
                    </div>
                    {h.error_message && (
                      <div className={styles.dlOptError}>
                        <AlertTriangle size={14} aria-hidden="true" /> {h.error_message}
                      </div>
                    )}
                    <dl className={styles.historyFacts}>
                      {historyMetaItems(h).map(([label, value]) => (
                        <div key={label}>
                          <dt>{label}</dt>
                          <dd>{value}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                );
              })}
            </div>
          )}
          <div id="history-pagination" className="pagination" />
        </div>
      )}

      {/* Modal de optimización (patrón legacy: categoría, perfil, nombre salida, estado GPU) */}
      {optimizeModal.open && optimizeModal.torrent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={handleCloseOptimizeModal}>
          <div className={`${styles.card} ${styles.dlOptimizeModal}`} onClick={(e) => e.stopPropagation()}>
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
              <p className="text-cine-secondary-70 text-sm"><strong>Tamaño:</strong> {sizeGB(optimizeModal.torrent.size_total)}</p>
              <p className="text-cine-secondary-70 text-sm">
                <strong>GPU:</strong>
                {gpuLoading ? "Verificando..."
                : gpuStatus?.gpu_available && gpuStatus?.gpu_name
                ? `✅ ${gpuStatus.gpu_name} detectada`
                : gpuStatus?.success === false
                ? "❌ Error verificando GPU"
                : "⚠️ Sin GPU (usando CPU)"}
              </p>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">
                  Categoría:
                </label>
                <select
                  value={optimizeCategory}
                  onChange={(e) => setOptimizeCategory(e.target.value)}
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                >
                  <option value="" disabled>
                    Seleccionar categoría...
                  </option>
                  {optimizeCategories.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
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
                  <option value="balanced">Equilibrado</option>
                  <option value="fast">Rápido</option>
                  <option value="high">Alta calidad</option>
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
                <p className="text-[10px] text-cine-secondary-60 mt-1">
                  Se normalizará a formato Título-(Año)-optimized.mp4. El año entre paréntesis se conserva.
                </p>
              </div>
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
                disabled={
                  isStartingOptimization ||
                  optimizeTorrent.isPending ||
                  !optimizeOutputName.trim() ||
                  !optimizeCategory
                }
                className="flex-1 px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 rounded text-white text-sm font-medium transition-colors"
              >
                {isStartingOptimization || optimizeTorrent.isPending
                  ? "⏳ Iniciando..."
                  : "🚀 Iniciar Optimización"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal de optimización de archivo (patrón legacy: GPU + rutas entrada/salida) */}
      {optimizeFileModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={handleCloseFileOptimizeModal}>
          <div className={`${styles.card} ${styles.dlOptimizeModal}`} onClick={(e) => e.stopPropagation()}>
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold text-cine-secondary">Optimizar Archivo</h2>
              <button
                onClick={handleCloseFileOptimizeModal}
                className="text-cine-secondary-70 hover:text-cine-secondary"
              >
                ×
              </button>
            </div>

            <div className="mb-4">
              <p className="text-cine-secondary-70 text-sm">
                <strong>GPU:</strong>
                {gpuLoading ? "Verificando..."
                : gpuStatus?.gpu_available && gpuStatus?.gpu_name
                ? `✅ ${gpuStatus.gpu_name} detectada`
                : gpuStatus?.success === false
                ? "❌ Error verificando GPU"
                : "⚠️ Sin GPU (usando CPU)"}
              </p>
            </div>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">
                  Ruta de entrada:
                </label>
                <input
                  type="text"
                  value={optimizeFileInput}
                  onChange={(e) => setOptimizeFileInput(e.target.value)}
                  placeholder="/ruta/absoluta/al/archivo.mkv"
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">Ruta de salida:</label>
                <input
                  type="text"
                  value={optimizeFileOutput}
                  onChange={(e) => setOptimizeFileOutput(e.target.value)}
                  placeholder="/ruta/absoluta/de/salida.mkv"
                  className="w-full px-3 py-2 bg-cine-secondary-10 border border-cine-secondary-20 rounded text-sm text-cine-secondary focus:outline-none focus:ring-2 focus:ring-cine-secondary"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-cine-secondary-70 mb-1">Perfil de optimización:</label>
                <select
                  value={optimizeFileProfile}
                  onChange={(e) => setOptimizeFileProfile(e.target.value)}
                  className="w-full px-3 py-2 bg-gray-900 border border-gray-600 rounded text-sm text-white focus:outline-none focus:ring-2 focus:ring-purple-500"
                >
                  <option value="balanced">Equilibrado</option>
                  <option value="fast">Rápido</option>
                  <option value="high">Alta calidad</option>
                </select>
              </div>
            </div>

            <div className="mt-6 flex gap-2">
              <button
                onClick={handleCloseFileOptimizeModal}
                className="flex-1 px-4 py-2 bg-cine-secondary-10 hover:bg-cine-secondary-20 rounded text-cine-secondary-70 text-sm font-medium transition-colors"
              >
                Cancelar
              </button>
              <button
                onClick={handleStartFileOptimization}
                disabled={isStartingOptimization}
                className="flex-1 px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 rounded text-white text-sm font-medium transition-colors"
              >
                {isStartingOptimization ? "⏳ Iniciando..." : "🚀 Iniciar Optimización"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
