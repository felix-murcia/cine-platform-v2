"use client"

import { Tv } from "lucide-react"
import { CastModal } from "./CastModal"

interface CastButtonProps {
  onCast: () => void
}

/** Botón "Enviar a TV" estilo legacy (cast-btn). */
export function CastButton({ onCast }: CastButtonProps) {
  return (
    <button className="play-ctrl-btn cast-btn" onClick={onCast} aria-label="Enviar a TV">
      <Tv aria-hidden="true" />
      <span className="cast-text">TV</span>
    </button>
  )
}
