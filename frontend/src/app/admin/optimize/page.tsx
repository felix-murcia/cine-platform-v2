"use client"

import { useState, useEffect, useCallback } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { OptimizationJobList } from '@/components/OptimizationJobList'
import styles from './page.module.css'

interface OptimizerProfile {
  name: string
  description: string
  preset: string
  video_bitrate: string
  audio_bitrate: string
  resolution: string
  maxrate: string
}

interface ProcessingStats {
  frames: number
  fps: number
  duration: string
  bitrate: string
  speed: string
}

interface VideoInfo {
  name: string
  duration: string
  resolution: string
  format: string
  vcodec: string
  acodec: string
  size: string
}

const PROFILE_NAMES: Record<string, string> = {
  ultra_fast: 'Ultra Rápido',
  fast: 'Rápido',
  balanced: 'Balanceado',
  high_quality: 'Alta Calidad',
  master: 'Master',
}

export default function AdminOptimizePage() {
  const [selectedProfile, setSelectedProfile] = useState<string>('balanced')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [processingStats, setProcessingStats] = useState<ProcessingStats | null>(null)
  const [videoInfo, setVideoInfo] = useState<VideoInfo | null>(null)

  const { data: profiles = [], isLoading: profilesLoading } = useQuery({
    queryKey: ['optimizer-profiles'],
    queryFn: async () => {
      const data = await apiClient.get<Record<string, OptimizerProfile>>('/optimizer/profiles')
      return data
    },
  })

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null
    setSelectedFile(file)
    setIsUploading(false)
  }, [])

  const handleUpload = useCallback(async () => {
    if (!selectedFile) return
    setIsUploading(true)
    setIsProcessing(true)

    const formData = new FormData()
    formData.append('video', selectedFile)
    formData.append('profile', selectedProfile)

    try {
      await apiClient.post<{ success: boolean }>('/process-file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    } catch {
      // error handling delegada al backend; UI se mantiene en estado de proceso
    }

    setIsUploading(false)
  }, [selectedFile, selectedProfile])

  const handleCancelUpload = useCallback(() => {
    setIsUploading(false)
    setIsProcessing(false)
    setSelectedFile(null)
  }, [])

  const handleCancelProcess = useCallback(() => {
    setIsProcessing(false)
    setProcessingStats(null)
    setVideoInfo(null)
  }, [])

  if (profilesLoading) {
    return (
      <div className={styles.container}>
        <header className={styles.pageTopbar}>
          <div className={styles.pageTopbarLeft}>
            <span className={styles.pageLabel}>Herramientas</span>
            <h1 className={styles.pageHeading}>Optimizador de Vídeo</h1>
          </div>
        </header>
        <div className={styles.loading}>
          Cargando perfiles…
        </div>
      </div>
    )
  }

  return (
    <div className={styles.container}>
      <header className={styles.pageTopbar}>
        <div className={styles.pageTopbarLeft}>
          <span className={styles.pageLabel}>Herramientas</span>
          <h1 className={styles.pageHeading}>Optimizador de Vídeo</h1>
        </div>
      </header>

      {/* 1. Perfil de optimización */}
      <section className={styles.cardProfile}>
        <div className={styles.cardBody}>
          <h5 className={styles.cardTitle}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <line x1="4" y1="6" x2="20" y2="6" />
              <line x1="4" y1="12" x2="14" y2="12" />
              <line x1="4" y1="18" x2="18" y2="18" />
              <circle cx="20" cy="6" r="2" />
              <circle cx="16" cy="12" r="2" />
              <circle cx="20" cy="18" r="2" />
            </svg>
            Perfil de Optimización
          </h5>
          <p className={styles.cardSubtitle}>Selecciona el equilibrio entre velocidad y calidad</p>
          <div className={styles.profileSelector}>
            <div className={styles.profilesGrid}>
              <div
                className={`${styles.profileCard} ${styles.selected}`}
                data-profile="balanced"
                onClick={() => setSelectedProfile('balanced')}
              >
                <div className={styles.profileTitle} style={{ color: '#e8a030' }}>
                  Balanceado
                </div>
                <div className={styles.profileDescription}>Wi-Fi - 720p (2 Mbps)</div>
                <div className={styles.profileBadges}>
                  <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>medium</span>
                  <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>CRF 23</span>
                  <span className={`${styles.profileBadge} ${styles.badgeSize}`}>1280:720</span>
                </div>
              </div>
              <div
                className={styles.profileCard}
                data-profile="fast"
                onClick={() => setSelectedProfile('fast')}
              >
                <div className={styles.profileTitle} style={{ color: '#60a5fa' }}>
                  Rápido
                </div>
                <div className={styles.profileDescription}>Tablet/4G - 480p (1 Mbps)</div>
                <div className={styles.profileBadges}>
                  <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>veryfast</span>
                  <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>CRF 23</span>
                  <span className={`${styles.profileBadge} ${styles.badgeSize}`}>854:480</span>
                </div>
              </div>
              <div
                className={styles.profileCard}
                data-profile="high_quality"
                onClick={() => setSelectedProfile('high_quality')}
              >
                <div className={styles.profileTitle} style={{ color: '#fd7e14' }}>
                  Alta Calidad
                </div>
                <div className={styles.profileDescription}>Fibra - 1080p (4 Mbps)</div>
                <div className={styles.profileBadges}>
                  <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>slow</span>
                  <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>CRF 23</span>
                  <span className={`${styles.profileBadge} ${styles.badgeSize}`}>1920:1080</span>
                </div>
              </div>
              <div
                className={styles.profileCard}
                data-profile="master"
                onClick={() => setSelectedProfile('master')}
              >
                <div className={styles.profileTitle} style={{ color: 'var(--a-accent)' }}>
                  Master
                </div>
                <div className={styles.profileDescription}>4K - Calidad original (8 Mbps)</div>
                <div className={styles.profileBadges}>
                  <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>slow</span>
                  <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>CRF 23</span>
                  <span className={`${styles.profileBadge} ${styles.badgeSize}`}>Original</span>
                </div>
              </div>
              <div
                className={styles.profileCard}
                data-profile="ultra_fast"
                onClick={() => setSelectedProfile('ultra_fast')}
              >
                <div className={styles.profileTitle} style={{ color: '#4caf7d' }}>
                  Ultra Rápido
                </div>
                <div className={styles.profileDescription}>Móvil/3G - 360p (500 kbps)</div>
                <div className={styles.profileBadges}>
                  <span className={`${styles.profileBadge} ${styles.badgeSpeed}`}>veryfast</span>
                  <span className={`${styles.profileBadge} ${styles.badgeQuality}`}>CRF 23</span>
                  <span className={`${styles.profileBadge} ${styles.badgeSize}`}>640:360</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Subir archivo de vídeo */}
      <section className={styles.cardProfile}>
        <div className={styles.cardBody}>
          <h5 className={styles.cardTitle}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
            Subir archivo de vídeo
          </h5>
          <div className={styles.uploadContainer}>
            <div className={styles.uploadRow}>
              <label htmlFor="video-input" className={styles.customFileUpload}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                  <line x1="12" y1="18" x2="12" y2="12" />
                  <line x1="9" y1="15" x2="15" y2="15" />
                </svg>
                Elegir archivo
              </label>
              <input
                id="video-input"
                type="file"
                name="video"
                accept=".mkv,.mp4,.avi,.mov,.flv,.wmv"
                className={styles.fileInput}
                required
                aria-label="Archivo de video"
                onChange={handleFileChange}
              />
              <span id="selected-file" className={styles.selectedFileLabel}>
                {selectedFile ? selectedFile.name : 'Ningún archivo seleccionado'}
              </span>
              <button
                id="upload-btn"
                type="button"
                className={`${styles.uploadBtn} ${isUploading || !selectedFile ? styles.disabled : ''}`}
                onClick={handleUpload}
                disabled={isUploading || !selectedFile}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <polyline points="16 16 12 12 8 16" />
                  <line x1="12" y1="12" x2="12" y2="21" />
                  <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3" />
                </svg>
                Subir
              </button>
              {isUploading && (
                <button
                  id="cancel-upload-btn"
                  type="button"
                  className={styles.cancelUploadBtn}
                  onClick={handleCancelUpload}
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
                    <line x1="18" y1="6" x2="6" y2="18" />
                    <line x1="6" y1="6" x2="18" y2="18" />
                  </svg>
                  Cancelar subida
                </button>
              )}
              {selectedFile && !isUploading && !isProcessing && (
                <div id="video-preview-container" className={styles.videoPreviewContainer}>
                  <h6>Vista previa</h6>
                  <video id="video-preview" controls className={styles.videoPreview} />
                </div>
              )}
              {isUploading && (
                <div id="upload-status" className={styles.uploadStatus}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px', fontSize: '13px', color: 'var(--a-text-2)' }}>
                    <span className={styles.spinner} />
                    <span id="status-text">Subiendo archivo…</span>
                    <span id="upload-percent">0%</span>
                  </div>
                  <div className={styles.uploadProgress}>
                    <div id="upload-progress-bar" className={styles.uploadProgressBar} style={{ width: '0%' }} />
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* 3. Estado de procesamiento */}
      {isProcessing && (
        <section id="progressContainer" className={styles.cardProfile}>
          <div className={styles.cardBody}>
            <h5 className={styles.cardTitle}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
              </svg>
              Progreso de Optimización
            </h5>
            <div className={styles.optProgressWrap}>
              <div id="progressBar" className={styles.optProgressBar} role="progressbar" style={{ width: '0%' }} aria-valuenow={0} aria-valuemin={0} aria-valuemax={100} />
            </div>
            <div id="current-profile-badge" className={styles.optBadge} style={{ display: 'inline-flex', textAlign: 'center', marginTop: '10px' }}>
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ display: 'inline', verticalAlign: 'middle', marginRight: '4px' }} aria-hidden="true">
                <line x1="4" y1="6" x2="20" y2="6" />
                <line x1="4" y1="12" x2="14" y2="12" />
                <line x1="4" y1="18" x2="18" y2="18" />
                <circle cx="20" cy="6" r="2" />
                <circle cx="16" cy="12" r="2" />
                <circle cx="20" cy="18" r="2" />
              </svg>
              Perfil: <span id="processing-profile">{PROFILE_NAMES[selectedProfile] ?? selectedProfile}</span>
              <span className={styles.spinner} style={{ width: '10px', height: '10px', borderWidth: '2px', marginLeft: '6px' }} />
            </div>
          </div>
        </section>
      )}

      {/* Botón cancelar proceso */}
      {isProcessing && (
        <div id="cancel-process-container" className={styles.cancelProcessContainer}>
          <button id="cancel-process-btn" className={styles.cancelProcessBtn} type="button" onClick={handleCancelProcess}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="10" />
              <rect x="9" y="9" width="6" height="6" />
            </svg>
            Cancelar Proceso
          </button>
        </div>
      )}

      {/* 4. Estado de procesamiento + Información del vídeo original */}
      <section id="estado-procesamiento" className={styles.cardProfile}>
        <div className={styles.cardBody}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h5 className={styles.cardTitle} style={{ margin: '0', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <line x1="18" y1="20" x2="18" y2="10" />
                <line x1="12" y1="20" x2="12" y2="4" />
                <line x1="6" y1="20" x2="6" y2="14" />
              </svg>
              Estado de procesamiento
            </h5>
            <span id="statusIcon" className={styles.statusDot} />
          </div>
          <p style={{ fontSize: '13px', color: 'var(--a-text-2)', marginBottom: '16px' }}>
            <strong style={{ color: 'var(--a-text-1)' }}>Archivo en proceso:</strong>
            <span id="currentFile">{selectedFile?.name ?? 'Ninguno'}</span>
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
              <tbody className={styles.processingState}>
                <tr>
                  <td id="stat-frames">{processingStats?.frames ?? '–'}</td>
                  <td id="stat-fps">{processingStats?.fps ?? '–'}</td>
                  <td id="stat-time">{processingStats?.duration ?? '–'}</td>
                  <td id="stat-bitrate">{processingStats?.bitrate ?? '–'}</td>
                  <td id="stat-speed">{processingStats?.speed ?? '–'}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <h5 className={styles.cardTitle} style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '24px' }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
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
                <tr><td>Nombre</td><td id="info-name">{videoInfo?.name ?? '–'}</td></tr>
                <tr><td>Duración</td><td id="info-duration">{videoInfo?.duration ?? '–'}</td></tr>
                <tr><td>Resolución</td><td id="info-resolution">{videoInfo?.resolution ?? '–'}</td></tr>
                <tr><td>Formato</td><td id="info-format">{videoInfo?.format ?? '–'}</td></tr>
                <tr><td>Códec vídeo</td><td id="info-vcodec">{videoInfo?.vcodec ?? '–'}</td></tr>
                <tr><td>Códec audio</td><td id="info-acodec">{videoInfo?.acodec ?? '–'}</td></tr>
                <tr><td>Tamaño</td><td id="info-size">{videoInfo?.size ?? '–'}</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Historial */}
      <section className={styles.cardProfile}>
        <div className={styles.cardBody}>
          <h5 className={styles.cardTitle}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <polyline points="12 8 12 12 14 14" />
              <path d="M3.05 11a9 9 0 1 1 .5 4m-.5 5v-5h5" />
            </svg>
            Historial de Procesamiento
          </h5>
          <OptimizationJobList />
        </div>
      </section>
    </div>
  )
}
