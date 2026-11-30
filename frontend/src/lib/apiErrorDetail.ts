/** Motivo que envía la API en un error de `apiClient` (`API error <status>: <body>`). */
export function apiErrorDetail(error: unknown): string | null {
  const body = error instanceof Error ? /^API error \d+: (\{[\s\S]*\})$/.exec(error.message)?.[1] : null
  if (!body) return null
  try {
    const { detail } = JSON.parse(body)
    return typeof detail === 'string' ? detail : null
  } catch {
    return null
  }
}
