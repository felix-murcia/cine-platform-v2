const MAIN_CAST_SIZE = 4

/** Protagonistas: los primeros del reparto, que llega ordenado por relevancia. */
export function mainCast(actors?: string | null): string[] {
  return (actors ?? '')
    .split(',')
    .map((name) => name.trim())
    .filter(Boolean)
    .slice(0, MAIN_CAST_SIZE)
}
