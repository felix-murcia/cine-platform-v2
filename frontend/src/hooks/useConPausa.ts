import { useEffect, useState } from 'react'

const PAUSA_MS = 250

/** El valor, una vez que deja de cambiar durante un instante. */
export function useConPausa(valor: string) {
  const [estable, setEstable] = useState(valor)
  useEffect(() => {
    const espera = setTimeout(() => setEstable(valor), PAUSA_MS)
    return () => clearTimeout(espera)
  }, [valor])
  return estable
}
