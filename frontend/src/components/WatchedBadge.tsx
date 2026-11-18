"use client"

import styles from './WatchedBadge.module.css'

export interface WatchedBadgeProps {
  isWatched: boolean
  variant?: "default" | "compact"
}

/**
 * Badge indicando que el contenido ya fue visto (completado).
 * Solo se renderiza cuando isWatched es true.
 */
export function WatchedBadge({ isWatched, variant = "default" }: WatchedBadgeProps) {
  if (!isWatched) return null

  return (
    <span
      data-testid="watched-badge"
      className={variant === "compact" ? styles.compact : styles.default}
    >
      Vista
    </span>
  )
}