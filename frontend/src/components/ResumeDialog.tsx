interface ResumeDialogProps {
  position: number
  onContinue: () => void
  onRestart: () => void
}

function formatTime(seconds: number): string {
  const total = Math.floor(seconds)
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const rest = String(total % 60).padStart(2, '0')
  if (hours === 0) return `${minutes}:${rest}`
  return `${hours}:${String(minutes).padStart(2, '0')}:${rest}`
}

/** Pregunta, sobre el vídeo, si seguir donde se dejó (149). */
export function ResumeDialog({ position, onContinue, onRestart }: ResumeDialogProps) {
  return (
    <div className="resume-overlay" role="dialog" aria-labelledby="resume-title">
      <p id="resume-title" className="resume-title">¿Continuar viendo?</p>
      <p className="resume-text">
        Dejaste la película en <strong>{formatTime(position)}</strong>
      </p>
      <div className="resume-actions">
        <button type="button" className="resume-btn" onClick={onRestart}>
          Desde el principio
        </button>
        <button
          type="button"
          className="resume-btn resume-btn-primary"
          onClick={onContinue}
          autoFocus
        >
          Continuar
        </button>
      </div>
    </div>
  )
}
