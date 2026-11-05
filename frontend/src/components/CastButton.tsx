"use client"

import { FilmIcon } from "@/lib/icons"
import { CastModal } from "./CastModal"

interface CastButtonProps {
  onCast: () => void
}

/** Botón "Enviar a TV" estilo legacy (cast-btn). */
export function CastButton({ onCast }: CastButtonProps) {
  return (
    <button className="play-ctrl-btn cast-btn" onClick={onCast}>
      <FilmIcon width={15} height={15} />
      <span className="cast-text">Enviar a TV</span>
    </button>
  )
}
