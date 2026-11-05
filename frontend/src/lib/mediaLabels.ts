export interface MediaBadge {
  text: string
  className: string
}

const DAY_MS = 24 * 60 * 60 * 1000

function startOfDay(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

/**
 * Etiqueta de fecha de adición con la misma semántica que el legacy:
 * HOY, AYER, HACE N DÍAS (hasta 7). Sin badge a partir de 8 días.
 */
export function dateBadgeLabel(
  createdAt?: string | null,
  now: Date = new Date()
): MediaBadge | null {
  if (!createdAt) return null

  const created = new Date(createdAt)
  if (Number.isNaN(created.getTime())) return null

  const days = Math.round(
    (startOfDay(now).getTime() - startOfDay(created).getTime()) / DAY_MS
  )

  if (days < 0) return null
  if (days === 0) return { text: 'HOY', className: 'hoy' }
  if (days === 1) return { text: 'AYER', className: 'ayer' }
  if (days <= 7) return { text: `HACE ${days} DÍAS`, className: 'semana' }
  return null
}

/** Etiqueta de idioma normalizada como en el legacy (Español / Inglés / otro). */
export function languageBadge(language?: string | null): MediaBadge | null {
  if (!language) return null

  const normalized = language.toLowerCase()
  const spanish = ['spanish', 'español', 'espanol', 'castellano']
  const english = ['english', 'inglés', 'ingles']

  if (spanish.some((term) => normalized.includes(term))) {
    return { text: 'Español', className: 'lang-es' }
  }
  if (english.some((term) => normalized.includes(term))) {
    return { text: 'Inglés', className: 'lang-en' }
  }

  return { text: language.split(',')[0].trim(), className: 'lang-other' }
}
