"use client"

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { KeyboardEvent, useEffect, useRef, useState } from 'react'
import { Search, X } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { moviePosterSrc } from '@/lib/poster'
import { PosterImage } from './PosterImage'
import styles from './CatalogSearch.module.css'

const MIN_LETRAS = 2
const PAUSA_MS = 250

interface Resultado {
  id: string
  title?: string
  name?: string
  year?: number | null
  genre?: string | null
  poster?: string | null
}

const SECCIONES = {
  movies: { etiqueta: 'Buscar películas', ruta: '/movies', poster: (r: Resultado) => moviePosterSrc(r.id, r.poster) },
  series: { etiqueta: 'Buscar series', ruta: '/series', poster: (r: Resultado) => r.poster },
}

function useConPausa(valor: string) {
  const [estable, setEstable] = useState(valor)
  useEffect(() => {
    const espera = setTimeout(() => setEstable(valor), PAUSA_MS)
    return () => clearTimeout(espera)
  }, [valor])
  return estable
}

export function CatalogSearch({ kind }: { kind: keyof typeof SECCIONES }) {
  const seccion = SECCIONES[kind]
  const router = useRouter()
  const caja = useRef<HTMLDivElement>(null)
  const [abierto, setAbierto] = useState(false)
  const [texto, setTexto] = useState('')
  const [activa, setActiva] = useState(-1)

  const escrito = texto.trim()
  const termino = useConPausa(escrito)
  const buscable = escrito.length >= MIN_LETRAS
  const consulta = useQuery({
    queryKey: ['search', kind, termino],
    queryFn: () =>
      apiClient.get<{ items: Resultado[] }>(
        `/catalog/${kind}/search?q=${encodeURIComponent(termino)}&limit=8`,
      ),
    enabled: abierto && termino.length >= MIN_LETRAS,
  })
  const alDia = buscable && termino === escrito
  const resultados = alDia ? (consulta.data?.items ?? []) : []

  const cerrar = () => {
    setAbierto(false)
    setTexto('')
    setActiva(-1)
  }

  useEffect(() => {
    if (!abierto) return
    const fuera = (event: Event) => {
      if (!caja.current?.contains(event.target as Node)) cerrar()
    }
    document.addEventListener('pointerdown', fuera)
    return () => document.removeEventListener('pointerdown', fuera)
  }, [abierto])

  const mover = (paso: number) => {
    const total = resultados.length
    if (total) setActiva((actual) => (Math.max(actual, paso > 0 ? -1 : 0) + paso + total) % total)
  }

  const teclas: Record<string, () => void> = {
    Escape: cerrar,
    ArrowDown: () => mover(1),
    ArrowUp: () => mover(-1),
    Enter: () => {
      const elegida = resultados[activa]
      if (elegida) router.push(`${seccion.ruta}/${elegida.id}`)
    },
  }

  const alPulsar = (event: KeyboardEvent) => {
    const accion = teclas[event.key]
    if (!accion) return
    event.preventDefault()
    accion()
  }

  const aviso = () => {
    if (!alDia || consulta.isPending) return 'Buscando…'
    if (consulta.isError) return 'No se pudo buscar'
    return resultados.length ? '' : 'Sin coincidencias'
  }

  if (!abierto) {
    return (
      <button type="button" className={styles.lupa} aria-label={seccion.etiqueta} onClick={() => setAbierto(true)}>
        <Search size={20} aria-hidden="true" />
      </button>
    )
  }

  return (
    <div ref={caja} className={styles.barra}>
      <div className={styles.campo}>
        <Search size={18} aria-hidden="true" />
        <input
          autoFocus
          type="text"
          role="combobox"
          aria-label={seccion.etiqueta}
          aria-expanded={resultados.length > 0}
          aria-controls="sugerencias"
          aria-activedescendant={activa >= 0 ? `sugerencia-${activa}` : undefined}
          autoComplete="off"
          enterKeyHint="search"
          placeholder={seccion.etiqueta}
          value={texto}
          onChange={(event) => {
            setTexto(event.target.value)
            setActiva(-1)
          }}
          onKeyDown={alPulsar}
        />
        <button type="button" aria-label="Cerrar búsqueda" onClick={cerrar}>
          <X size={18} aria-hidden="true" />
        </button>
      </div>

      {buscable && (
        <div className={styles.panel}>
          <p role="status" className={styles.aviso}>{aviso()}</p>
          <ul id="sugerencias" role="listbox" aria-label="Sugerencias">
            {resultados.map((resultado, i) => (
              <li key={resultado.id} id={`sugerencia-${i}`} role="option" aria-selected={i === activa}>
                <Link href={`${seccion.ruta}/${resultado.id}`} className={styles.sugerencia} tabIndex={-1}>
                  <span className={styles.caratula}>
                    <PosterImage src={seccion.poster(resultado) || '/images/default.avif'} alt="" />
                  </span>
                  <span className={styles.datos}>
                    <strong>{resultado.title ?? resultado.name}</strong>
                    <small>{[resultado.year, resultado.genre].filter(Boolean).join(' · ')}</small>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
