"use client";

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
  X,
  CheckCircle,
  AlertCircle,
  Clock,
  TrendingUp,
} from "lucide-react";
import styles from "./page.module.css";
import {
  useCreateOptimizationJob,
  useOptimizationJob,
  useUpdateOptimizationJobStatus,
} from "@/components/useOptimizationJob";

export default function OptimizePage() {
  const [activeStep, setActiveStep] = useState<
    "profiles" | "upload" | "progress" | "done"
  >("profiles");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedProfile, setSelectedProfile] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState("Listo para procesar");
  const [jobId, setJobId] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [showUploadProgress, setShowUploadProgress] = useState(false);

  const profiles = [
    {
      name: "Rápido",
      desc: "Máxima velocidad, calidad aceptable",
      crf: "28",
      badges: ["speed"],
    },
    {
      name: "Balanceado",
      desc: "Buen equilibrio velocidad/calidad",
      crf: "23",
      badges: ["quality", "size"],
    },
    {
      name: "Calidad",
      desc: "Mejor calidad, procesamiento más lento",
      crf: "18",
      badges: ["quality"],
    },
  ];

  const createJob = useCreateOptimizationJob();
  const { data: job, isLoading: isLoadingJob, error: jobError } = useOptimizationJob(
    jobId ?? ""
  );
  const updateStatus = useUpdateOptimizationJobStatus();

  const handleUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    if (file) setStatusText(`Archivo seleccionado: ${file.name}`);
  };

  const startOptimization = async () => {
    if (!selectedFile || !selectedProfile) return;
    setActiveStep("progress");
    setProgress(0);
    setShowUploadProgress(true);
    setUploadProgress(0);
    setStatusText("Subiendo archivo…");

    // Simulate upload progress
    const uploadInterval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 90) {
          clearInterval(uploadInterval);
          return 90;
        }
        return prev + 10;
      });
    }, 200);

    try {
      const created = await createJob.mutateAsync({
        movie_id: selectedFile.name,
        profile: selectedProfile,
      });
      clearInterval(uploadInterval);
      setUploadProgress(100);
      setJobId(created.id);
      setStatusText("Optimizando vídeo…");
    } catch (error) {
      clearInterval(uploadInterval);
      setShowUploadProgress(false);
      setActiveStep("profiles");
      setStatusText("Error al iniciar la optimización");
      console.error(error);
    }
  };

  const cancelOptimization = () => {
    setActiveStep("profiles");
    setProgress(0);
    setShowUploadProgress(false);
    setUploadProgress(0);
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
      case "queued":
        return "En cola";
      case "processing":
        return "Procesando";
      case "completed":
        return "Completado";
      case "failed":
        return "Fallido";
      default:
        return s ?? "—";
    }
  };

  const jobProgress = (s: string | undefined): number => {
    switch (s) {
      case "queued":
        return 0;
      case "processing":
        return 50;
      case "completed":
        return 100;
      case "failed":
        return 0;
      default:
        return progress;
    }
  };

  const statusBadgeClass = (s: string | undefined): string => {
    switch (s) {
      case "completed":
        return styles.badgeOk;
      case "failed":
        return styles.badgeFail;
      case "processing":
      case "queued":
        return styles.badgeWarn;
      default:
        return styles.badgeWarn;
    }
  };

  return (
    <div className={styles.container}>
      {/* Page Topbar */}
      <div className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Herramientas</span>
          <h1 className={styles.pageHeading}>Optimizador de Vídeo</h1>
        </div>
      </div>

      {/* Perfil de Optimización */}
      <div className={styles.card} id="profile-card">
        <div className={styles.cardBody}>
          <h5 className={styles.cardTitle}>
            <Layout
              width={14}
              height={14}
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={2}
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <line x1="4" y1="6" x2="20" y2="6" />
              <line x1="4" y1="12" x2="14" y2="12" />
              <line x1="4" y1="18" x2="18" y2="18" />
              <circle cx="20" cy="6" r="2" />
              <circle cx="16" cy="12" r="2" />
              <circle cx="20" cy="18" r="2" />
            </Layout>
            Perfil de Optimización
          </h5>
          <p className={styles.cardSubtitle}>
            Selecciona el equilibrio entre velocidad y calidad
          </p>

          <div className={styles.profileSelector}>
            <div className={styles.profilesGrid} id="profile-container">
              {profiles.map((p) => (
                <div
                  key={p.name}
                  className={`${styles.profileCard} ${
                    selectedProfile === p.name ? styles.selected : ""
                  }`}
                  onClick={() => setSelectedProfile(p.name)}
                >
                  <p className={styles.profileTitle}>{p.name}</p>
                  <p className={styles.profileDescription}>{p.desc}</p>
                  <span
                    className={`${styles.profileBadge} ${styles.badgeSpeed}`}
                    style={{ fontSize: "10px" }}
                  >
                    CRF {p.crf}
                  </span>
                  <div className={styles.profileBadges}>
                    {p.badges.includes("speed") && (
                      <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>
                        Velocidad
                      </span>
                    )}
                    {p.badges.includes("quality") && (
                      <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>
                        Calidad
                      </span>
                    )}
                    {p.badges.includes("size") && (
                      <span className={`${styles.profileBadge} ${styles.badgeSize}`}>
                        Tamaño
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ marginTop: "24px", display: "flex", gap: "8px" }}>
            <button
              className={styles.btnPrimary}
              onClick={() => setActiveStep("upload")}
              disabled={!selectedProfile}
            >
              Continuar
            </button>
          </div>
        </div>
      </div>

      {/* Estimación de tamaño */}
      {(activeStep === "upload" ||
        activeStep === "progress" ||
        activeStep === "done") && (
        <div
          className={`${styles.card} ${styles.estimateInfo} show`}
          id="estimate-info"
        >
          <div className={styles.cardBody}>
            <h5 className={styles.cardTitle}>
              <BarChart3
                width={14}
                height={14}
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <rect x="4" y="2" width="16" height="20" rx="2" />
                <line x1="8" y1="6" x2="16" y2="6" />
                <line x1="8" y1="10" x2="16" y2="10" />
                <line x1="8" y1="14" x2="12" y2="14" />
              </BarChart3>
              Estimación de tamaño
            </h5>
            <div className={styles.metricsRow}>
              <div className={styles.metric}>
                <div className={styles.metricValue} id="estimate-original">
                  0 MB
                </div>
                <div className={styles.metricLabel}>Original</div>
              </div>
              <div className={styles.metric}>
                <div className={styles.metricValue} id="estimate-final">
                  0 MB
                </div>
                <div className={styles.metricLabel}>Estimado final</div>
              </div>
              <div className={styles.metric}>
                <div className={styles.metricValue} id="estimate-ratio">
                  0%
                </div>
                <div className={styles.metricLabel}>Compresión</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Subir archivo de vídeo */}
      {(activeStep === "upload" ||
        activeStep === "progress" ||
        activeStep === "done") && (
        <div className={styles.card} id="upload-card">
          <div className={styles.cardBody}>
            <h5 className={styles.cardTitle}>
              <Upload
                width={14}
                height={14}
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="17 8 12 3 7 8" />
                <line x1="12" y1="3" x2="12" y2="15" />
              </Upload>
              Subir archivo de vídeo
            </h5>
            <div id="upload-container" className={styles.uploadRow}>
              <label
                htmlFor="video-input"
                className={`${styles.customFileUpload} ${styles.btn}`}
              >
                <svg
                  width={14}
                  height={14}
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="12" y1="18" x2="12" y2="12" />
                  <line x1="9" y1="15" x2="15" y2="15" />
                </svg>
                Elegir archivo
                <input
                  type="file"
                  id="video-input"
                  name="video"
                  accept=".mkv,.mp4,.avi,.mov,.flv,.wmv"
                  required
                  className={styles.fileInput}
                  onChange={handleUpload}
                />
              </label>
              <span
                id="selected-file"
                className={styles.selectedFileLabel}
              >
                {selectedFile ? selectedFile.name : "Ningún archivo seleccionado"}
              </span>
              <button
                type="button"
                id="upload-btn"
                className={`${styles.uploadBtn} ${styles.btn}`}
                disabled={!selectedFile || createJob.isPending}
                onClick={startOptimization}
              >
                <svg
                  width={14}
                  height={14}
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <polyline points="16 16 12 12 8 16" />
                  <line x1="12" y1="12" x2="12" y2="21" />
                  <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3" />
                </svg>
                Subir
              </button>
            </div>

            <div
              id="video-preview-container"
              className={styles.videoPreviewContainer}
              style={{ display: "none" }}
            >
              <h6>Vista previa</h6>
              <video id="video-preview" className={styles.videoPreview} controls />
            </div>

            {showUploadProgress && (
              <div id="upload-status" style={{ marginTop: "12px" }}>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "8px",
                    marginBottom: "8px",
                    fontSize: "13px",
                    color: "var(--o-text-2)",
                  }}
                >
                  <span className={styles.spinner} />
                  <span id="status-text">
                    Subiendo archivo… <span id="upload-percent">{uploadProgress}%</span>
                  </span>
                </div>
                <div className={styles.uploadProgress}>
                  <div
                    id="upload-progress-bar"
                    className={styles.uploadProgressBar}
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
                <button
                  id="cancel-upload-btn"
                  className={`${styles.cancelUploadBtn} ${styles.btn}`}
                  style={{ display: "none", marginTop: "8px" }}
                >
                  <svg
                    width={12}
                    height={12}
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={2.5}
                    strokeLinecap="round"
                    aria-hidden="true"
                  >
                    <line x1="18" y1="6" x2="6" y2="18" />
                    <line x1="6" y1="6" x2="18" y2="18" />
                  </svg>
                  Cancelar subida
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Progreso de Optimización */}
      {activeStep === "progress" && (
        <div className={styles.card} id="progressContainer">
          <div className={styles.cardBody}>
            <h5 className={styles.cardTitle}>
              <Activity
                width={14}
                height={14}
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
                className="animate-spin"
              >
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
              </Activity>
              Progreso de Optimización
            </h5>

            {isLoadingJob ? (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  padding: "40px 0",
                }}
              >
                <p style={{ color: "var(--o-text-2)" }}>
                  Consultando estado del trabajo…
                </p>
              </div>
            ) : (
              <>
                <div className={styles.progressWrap}>
                  <div
                    id="progressBar"
                    className={styles.progressBar}
                    role="progressbar"
                    style={{ width: `${jobProgress(job?.status)}%` }}
                    aria-valuenow={jobProgress(job?.status)}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    <span id="progressText" style={{ display: "none" }}>
                      {jobProgress(job?.status)}%
                    </span>
                  </div>
                </div>

                <div
                  id="current-profile-badge"
                  style={{
                    display: selectedProfile ? "block" : "none",
                    textAlign: "center",
                    marginTop: "10px",
                  }}
                >
                  <span className={styles.optBadge}>
                    <svg
                      width={11}
                      height={11}
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth={2}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      style={{
                        display: "inline",
                        verticalAlign: "middle",
                        marginRight: "4px",
                      }}
                      aria-hidden="true"
                    >
                      <line x1="4" y1="6" x2="20" y2="6" />
                      <line x1="4" y1="12" x2="14" y2="12" />
                      <line x1="4" y1="18" x2="18" y2="18" />
                      <circle cx="20" cy="6" r="2" />
                      <circle cx="16" cy="12" r="2" />
                      <circle cx="20" cy="18" r="2" />
                    </svg>
                    Perfil: <span id="processing-profile">{selectedProfile}</span>
                    <span
                      className={styles.spinner}
                      style={{
                        width: "10px",
                        height: "10px",
                        borderWidth: "2px",
                        marginLeft: "6px",
                      }}
                    />
                  </span>
                </div>

                <div
                  className={styles.cancelProcessContainer}
                  id="cancel-process-container"
                >
                  <button
                    id="cancel-process-btn"
                    className={styles.cancelProcessBtn}
                    onClick={cancelOptimization}
                  >
                    <svg
                      width={16}
                      height={16}
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth={2}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      aria-hidden="true"
                    >
                      <circle cx="12" cy="12" r="10" />
                      <rect x="9" y="9" width="6" height="6" />
                    </svg>
                    Cancelar Proceso
                  </button>
                </div>

                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    fontSize: "13px",
                    marginTop: "8px",
                  }}
                >
                  <span className={styles.statusText}>
                    {statusLabel(job?.status)}
                  </span>
                  <span className={styles.statusValue}>
                    {jobProgress(job?.status)}%
                  </span>
                </div>

                <div style={{ display: "flex", gap: "8px", marginTop: "16px" }}>
                  <button
                    onClick={cancelOptimization}
                    className={`${styles.btn} ${styles.btnDanger}`}
                  >
                    <Square size={14} /> Cancelar
                  </button>
                  <button
                    onClick={handleMarkCompleted}
                    disabled={
                      updateStatus.isPending || job?.status !== "processing"
                    }
                    className={`${styles.btn} ${styles.btnSuccess}`}
                  >
                    <CheckCircle size={14} /> Marcar como completado
                  </button>
                </div>

                {jobError && (
                  <p
                    style={{
                      marginTop: "8px",
                      color: "var(--o-error)",
                      fontSize: "13px",
                    }}
                  >
                    Error consultando el estado del trabajo.
                  </p>
                )}

                {job?.status === "completed" && (
                  <p
                    style={{
                      marginTop: "8px",
                      color: "var(--o-ok)",
                      fontSize: "13px",
                    }}
                  >
                    El trabajo se ha completado.
                  </p>
                )}

                {job?.status === "failed" && (
                  <p
                    style={{
                      marginTop: "8px",
                      color: "var(--o-error)",
                      fontSize: "13px",
                    }}
                  >
                    El trabajo falló: {job.error_message ?? "—"}
                  </p>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* Estado de procesamiento / Done */}
      {activeStep === "done" && (
        <div className={styles.card} id="estado-procesamiento">
          <div className={styles.cardBody}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "16px",
              }}
            >
              <h5
                className={styles.cardTitle}
                style={{ margin: 0, display: "flex", alignItems: "center", gap: "8px" }}
              >
                <FileText
                  width={14}
                  height={14}
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <line x1="18" y1="20" x2="18" y2="10" />
                  <line x1="12" y1="20" x2="12" y2="4" />
                  <line x1="6" y1="20" x2="6" y2="14" />
                </FileText>
                Estado de procesamiento
              </h5>
              <span
                className={`${styles.statusDot} ${styles.statusDotActive}`}
                id="statusIcon"
              />
            </div>

            <p style={{ fontSize: "13px", color: "var(--o-text-2)", marginBottom: "16px" }}>
              <strong style={{ color: "var(--o-text-1)" }}>Archivo en proceso:</strong>
              <span id="currentFile">{selectedFile?.name ?? "Ninguno"}</span>
            </p>

            <div className={styles.tableWrap}>
              <table className={`${styles.optTable} ${styles.optTableCenter}`}>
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
                    <td id="stat-frames">–</td>
                    <td id="stat-fps">–</td>
                    <td id="stat-time">–</td>
                    <td id="stat-bitrate">–</td>
                    <td id="stat-speed">–</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <h5
              className={styles.cardTitle}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "8px",
                marginTop: "24px",
              }}
            >
              <svg
                width={14}
                height={14}
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <rect x="2" y="2" width="20" height="20" rx="2.18" ry="2.18" />
                <line x1="7" y1="2" x2="7" y2="22" />
                <line x1="17" y1="2" x2="17" y2="22" />
                <line x1="2" y1="12" x2="22" y2="12" />
                <line x1="2" y1="7" x2="7" y2="7" />
                <line x1="2" y1="17" x2="7" y2="17" />
                <line x1="17" y1="17" x2="22" y2="17" />
                <line x1="17" y1="7" x2="22" y2="7" />
              </svg>
              Información del vídeo original
            </h5>
            <div className={styles.tableWrap}>
              <table className={`${styles.optTable} ${styles.optTableStriped}`}>
                <tbody>
                  <tr>
                    <td>Nombre</td>
                    <td id="info-name">{selectedFile?.name ?? "–"}</td>
                  </tr>
                  <tr>
                    <td>Duración</td>
                    <td id="info-duration">–</td>
                  </tr>
                  <tr>
                    <td>Resolución</td>
                    <td id="info-resolution">–</td>
                  </tr>
                  <tr>
                    <td>Formato</td>
                    <td id="info-format">–</td>
                  </tr>
                  <tr>
                    <td>Codec vídeo</td>
                    <td id="info-vcodec">–</td>
                  </tr>
                  <tr>
                    <td>Codec audio</td>
                    <td id="info-acodec">–</td>
                  </tr>
                  <tr>
                    <td>Tamaño</td>
                    <td id="info-size">
                      {selectedFile
                        ? (selectedFile.size / 1024 / 1024).toFixed(2) + " MB"
                        : "–"}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div style={{ display: "flex", gap: "8px", marginTop: "24px" }}>
              <button
                onClick={() => {
                  setActiveStep("upload");
                  setJobId(null);
                }}
                className={`${styles.btn} ${styles.btnDanger}`}
              >
                <Play size={14} /> Procesar otro
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Historial de Procesamiento */}
      <div className={styles.card}>
        <div className={styles.cardBody}>
          <h5 className={styles.cardTitle}>
            <History
              width={14}
              height={14}
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={2}
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <polyline points="12 8 12 12 14 14" />
              <path d="M3.05 11a9 9 0 1 1 .5 4m-.5 5v-5h5" />
            </History>
            Historial de Procesamiento
          </h5>
          <div className={styles.tableWrap}>
            <table className={styles.optTable}>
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
              <tbody id="history">
                <tr>
                  <td className={styles.statusText}>Sin procesos aún.</td>
                  <td colSpan={5} className={styles.statusText} />
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}