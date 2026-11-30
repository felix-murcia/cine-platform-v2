"use client"

import styles from './WatchedBadge.module.css'

export interface WatchedBadgeProps {
  isWatched: boolean
  variant?: "default" | "compact"
}

/**
 * Check sobre la carátula cuando el contenido ya fue visto (completado).
 * Solo se renderiza cuando isWatched es true.
 */
export function WatchedBadge({ isWatched, variant = "default" }: WatchedBadgeProps) {
  if (!isWatched) return null

  return (
    <span
      data-testid="watched-badge"
      role="img"
      aria-label="Vista"
      title="Vista"
      className={variant === "compact" ? styles.compact : styles.default}
    >
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <polyline points="20 6 9 17 4 12" />
      </svg>
    </span>
  )
}
