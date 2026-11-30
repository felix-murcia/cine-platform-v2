"use client"

import { useState } from 'react'

/** A partir de este largo la sinopsis no cabe en tres líneas de un móvil. */
const SINOPSIS_LARGA = 160

export function Synopsis({ text }: { text: string }) {
  const [abierta, setAbierta] = useState(false)
  const larga = text.length > SINOPSIS_LARGA

  return (
    <div>
      <p className={larga && !abierta ? 'plot plot-clamped' : 'plot'}>{text}</p>
      {larga && (
        <button type="button" className="plot-more" aria-expanded={abierta} onClick={() => setAbierta(!abierta)}>
          {abierta ? 'Ver menos' : 'Ver más'}
        </button>
      )}
    </div>
  )
}

const iniciales = (nombre: string) =>
  nombre.split(/\s+/).slice(0, 2).map((parte) => parte[0]).join('').toUpperCase()

export function CastRow({ names }: { names: string[] }) {
  return (
    <section className="cast-section">
      <h2 className="cast-title">Reparto</h2>
      <ul className="cast-list">
        {names.map((nombre, i) => (
          <li key={i} className="cast-item">
            <span className="cast-avatar" aria-hidden="true">{iniciales(nombre)}</span>
            <span>{nombre}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
