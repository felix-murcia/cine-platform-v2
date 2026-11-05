"use client"

import { FilmIcon } from "@/lib/icons"
import { CastModal } from "./CastModal"

interface CastButtonProps {
  onCast: () => void
}

export function CastButton({ onCast }: CastButtonProps) {
  return (
    <button className="play-cast-btn" onClick={onCast}>
      <FilmIcon width={16} height={16} />
      <span className="text-sm font-medium text-cine-secondary-70">Enviar a TV</span>
    </button>
  )
}