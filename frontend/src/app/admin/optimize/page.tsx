"use client";

export const dynamic = 'force-dynamic'
import { useState } from "react";
import {
  Layout,
  BarChart3,
  Upload,
  Activity,
  FileText,
  History,
  Sparkles,
  Play,
  Square,
} from "lucide-react";
import {
  useCreateOptimizationJob,
  useOptimizationJob,
  useUpdateOptimizationJobStatus,
} from "@/components/useOptimizationJob";

export default function OptimizePage() {
  const [activeStep, setActiveStep] = useState<"profiles" | "upload" | "progress" | "done">("profiles");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState("Listo para procesar");
  const [jobId, setJobId] = useState<string | null>(null);

  const profiles = [
    { name: "Rápido", desc: "Máxima velocidad, calidad aceptable", crf: "28" },
    { name: "Balanceado", desc: "Buen equilibrio velocidad/calidad", crf: "23" },
    { name: "Calidad", desc: "Mejor calidad, procesamiento más lento", crf: "18" },
  ];

  const createJob = useCreateOptimizationJob();
  const { data: job, isLoading: isLoadingJob, error: jobError } = useOptimizationJob(jobId ?? '');
  const updateStatus = useUpdateOptimizationJobStatus();

  const handleUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    if (file) setStatusText(`Archivo seleccionado: ${file.name}`);
  };

  const startOptimization = async () => {
    if (!selectedFile) return;
    setActiveStep("progress");
    setProgress(0);
    setStatusText("Iniciando optimización...");

    try {
      const created = await createJob.mutateAsync({
        movie_id: selectedFile.name,
        profile: "1080p",
      });
      setJobId(created.id);
    } catch (error) {
      setActiveStep("profiles");
      setStatusText("Error al iniciar la optimización");
      console.error(error);
    }
  };

  const cancelOptimization = () => {
    setActiveStep("profiles");
    setProgress(0);
    setStatusText("Listo para procesar");
    setJobId(null);
  };

  const handleMarkCompleted = async () => {
    if (!jobId) return;
    try {
      await updateStatus.mutateAsync({ jobId, status: "completed" });
    } catch (error) {
      console.error(error);
    }
  };

  const statusLabel = (s: string | undefined): string => {
    switch (s) {
      case 'queued': return 'En cola';
      case 'processing': return 'Procesando';
      case 'completed': return 'Completado';
      case 'failed': return 'Fallido';
      default: return s ?? '—';
    }
  };

  const jobProgress = (s: string | undefined): number => {
    switch (s) {
      case 'queued': return 0;
      case 'processing': return 50;
      case 'completed': return 100;
      case 'failed': return 0;
      default: return progress;
    }
  };

  return (
    <div className="space-y-8">
      {/* Page topbar */}
      <div className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Herramientas</span>
          <h1 className="page-heading">Optimizador de Vídeo</h1>
        </div>
        <div className="page-topbar-right flex items-center gap-4"></div>
      </div>

      {/* Perfil de Optimización */}
      <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
        <div className="flex items-center gap-2 mb-4">
          <Layout size={14} className="text-amber-400" />
          <h3 className="font-bold text-slate-100">Perfil de Optimización</h3>
        </div>
        <p className="text-sm text-cine-secondary-70 mb-6">
          Selecciona el equilibrio entre velocidad y calidad
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {profiles.map((p) => (
            <div
              key={p.name}
              className={`p-4 border border-white-7 rounded-none text-center cursor-pointer hover:border-cine-accent-50 transition-colors ${
                activeStep === "profiles" ? "bg-slate-950/50" : "bg-slate-900"
              }`}
            >
              <p className="text-sm font-semibold text-cine-secondary mb-1">{p.name}</p>
              <p className="text-xs text-slate-500 mb-2">{p.desc}</p>
              <span className="text-xs text-amber-400 font-mono">CRF {p.crf}</span>
            </div>
          ))}
        </div>
        <div className="mt-6 flex gap-2">
          <button
            onClick={() => setActiveStep("upload")}
            className="px-4 py-2 bg-cine-accent text-[#0b0b10] font-semibold text-sm rounded-none hover:opacity-90 transition-colors"
          >
            Continuar
          </button>
        </div>
      </div>

      {/* Estimación de tamaño */}
      {activeStep === "upload" || activeStep === "progress" || activeStep === "done" ? (
        <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
          <div className="flex items-center gap-2 mb-4">
            <BarChart3 size={14} className="text-amber-400" />
            <h3 className="font-bold text-slate-100">Estimación de tamaño</h3>
          </div>
          <div className="opt-metrics-row">
            <div className="opt-metric">
              <span className="opt-metric-value">0 MB</span>
              <span className="opt-metric-label">Original</span>
            </div>
            <div className="opt-metric">
              <span className="opt-metric-value">0 MB</span>
              <span className="opt-metric-label">Estimado final</span>
            </div>
            <div className="opt-metric">
              <span className="opt-metric-value">0%</span>
              <span className="opt-metric-label">Compresión</span>
            </div>
          </div>
        </div>
      ) : null}

      {/* Subir archivo de vídeo */}
      {activeStep === "upload" || activeStep === "progress" || activeStep === "done" ? (
        <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
          <div className="flex items-center gap-2 mb-4">
            <Upload size={14} className="text-amber-400" />
            <h3 className="font-bold text-slate-100">Subir archivo de vídeo</h3>
          </div>
          <div className="opt-upload-row">
            <label className="opt-file-label">
              Elegir archivo
              <input type="file" accept=".mkv,.mp4,.avi,.mov,.flv,.wmv" onChange={handleUpload} className="hidden" />
            </label>
            <span className="opt-selected-file">
              {selectedFile ? selectedFile.name : "Ningún archivo seleccionado"}
            </span>
            <button
              className="opt-upload-btn"
              disabled={!selectedFile || createJob.isPending}
              onClick={startOptimization}
            >
              Subir
            </button>
          </div>
          <div id="video-preview-container" style={{ display: "none" }}>
            <h6 className="text-sm text-slate-400 mt-4">Vista previa</h6>
          </div>
          {activeStep === "progress" && (
            <div id="upload-status" className="mt-4">
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8, fontSize: "13px", color: "var(--text-secondary)" }}>
                <span className="opt-progress-wrap" style={{ width: "100px", height: "4px", flexShrink: 0 }}>
                  <div className="opt-progress-bar" style={{ width: "100%" }} />
                </span>
                <span>{statusText}</span>
              </div>
            </div>
          )}
        </div>
      ) : null}

      {/* Progreso de Optimización */}
      {activeStep === "progress" ? (
        <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
          <div className="flex items-center gap-2 mb-4">
            <Activity size={14} className="text-amber-400 animate-spin" />
            <h3 className="font-bold text-slate-100">Progreso de Optimización</h3>
          </div>
          {isLoadingJob ? (
            <div className="flex flex-col items-center justify-center py-20">
              <p className="text-cine-secondary-70">Consultando estado del trabajo...</p>
            </div>
          ) : (
            <>
              <div className="opt-progress-wrap mb-4">
                <div className="opt-progress-bar" style={{ width: `${jobProgress(job?.status)}%` }} />
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-400">{statusLabel(job?.status)}</span>
                <span className="font-mono text-amber-400">{jobProgress(job?.status)}%</span>
              </div>
              <div className="mt-4 flex gap-2">
                <button
                  onClick={cancelOptimization}
                  className="px-4 py-2 text-slate-400 hover:text-white transition-colors text-sm"
                >
                  <Square size={14} /> Cancelar
                </button>
                <button
                  onClick={handleMarkCompleted}
                  disabled={updateStatus.isPending || job?.status !== 'processing'}
                  className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm rounded-none transition-colors disabled:opacity-50"
                >
                  Marcar como completado
                </button>
              </div>
              {jobError && (
                <p className="mt-2 text-red-400 text-sm">Error consultando el estado del trabajo.</p>
              )}
              {job?.status === 'completed' && (
                <p className="mt-2 text-green-400 text-sm">El trabajo se ha completado.</p>
              )}
              {job?.status === 'failed' && (
                <p className="mt-2 text-red-400 text-sm">El trabajo falló: {job.error_message ?? '—'}</p>
              )}
            </>
          )}
        </div>
      ) : null}

      {/* Estado de procesamiento */}
      {activeStep === "done" ? (
        <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-slate-100 flex items-center gap-2">
              <FileText size={14} className="text-amber-400" />
              Estado de procesamiento
            </h3>
            <span className="text-xs font-mono text-green-400">Completado</span>
          </div>
          <p className="text-sm text-cine-secondary-70 mb-4">
            <strong className="text-slate-200">Archivo en proceso:</strong> {selectedFile?.name ?? "—"}
          </p>
          <div className="table-wrap mb-6">
            <table className="opt-table opt-table-center">
              <thead>
                <tr>
                  <th>Frames</th>
                  <th>FPS</th>
                  <th>Duración</th>
                  <th>Bitrate</th>
                  <th>Velocidad</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>–</td>
                  <td>–</td>
                  <td>–</td>
                  <td>–</td>
                  <td>–</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="flex items-center gap-2 mb-2">
            <FileText size={14} className="text-amber-400" />
            <h5 className="font-bold text-slate-100 text-sm">Información del vídeo original</h5>
          </div>
          <div className="table-wrap">
            <table className="opt-table opt-table-striped">
              <tbody>
                <tr><td className="w-1/3">Nombre</td><td>{selectedFile?.name ?? "–"}</td></tr>
                <tr><td>Duración</td><td>–</td></tr>
                <tr><td>Resolución</td><td>–</td></tr>
                <tr><td>Formato</td><td>–</td></tr>
                <tr><td>Codec vídeo</td><td>–</td></tr>
                <tr><td>Codec audio</td><td>–</td></tr>
                <tr><td>Tamaño</td><td>{selectedFile ? (selectedFile.size / 1024 / 1024).toFixed(2) + " MB" : "–"}</td></tr>
              </tbody>
            </table>
          </div>
          <div className="mt-6 flex gap-2">
            <button
              onClick={() => setActiveStep("upload")}
              className="px-4 py-2 text-slate-400 hover:text-white transition-colors text-sm"
            >
              <Play size={14} /> Procesar otro
            </button>
          </div>
        </div>
      ) : null}

      {/* Historial de Procesamiento */}
      <div className="bg-slate-900 border border-white-7 rounded-none p-6 shadow-md">
        <div className="flex items-center gap-2 mb-4">
          <History size={14} className="text-amber-400" />
          <h3 className="font-bold text-slate-100">Historial de Procesamiento</h3>
        </div>
        <div className="table-wrap">
          <table className="opt-table">
            <thead>
              <tr>
                <th>Nombre del Vídeo</th>
                <th>Perfil</th>
                <th>Estado</th>
                <th>Fecha/Hora Fin</th>
                <th>Duración Proceso</th>
                <th>Tamaño</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="text-slate-400">Sin procesos aún.</td>
                <td colSpan={5} className="text-slate-400" />
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
