import { createRoot } from 'react-dom/client'
import { describe, it, expect, afterEach, vi } from 'vitest'
import { PosterImage } from './PosterImage'

const env = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }
const actPrevio = env.IS_REACT_ACT_ENVIRONMENT

afterEach(() => {
  env.IS_REACT_ACT_ENVIRONMENT = actPrevio
  document.body.innerHTML = ''
})

describe('PosterImage con la imagen en caché (hallazgo 122)', () => {
  it('sigue visible si carga antes de que terminen los efectos del montaje', async () => {
    // Sin `act`: los efectos se ejecutan después del pintado, como en el navegador.
    env.IS_REACT_ACT_ENVIRONMENT = false
    const host = document.body.appendChild(document.createElement('div'))
    const imagen = () => host.querySelector<HTMLImageElement>('[data-testid="poster-image"]')
    // La caché responde en cuanto la imagen entra en el documento.
    new MutationObserver((_, observer) => {
      if (!imagen()) return
      observer.disconnect()
      imagen()!.dispatchEvent(new Event('load'))
    }).observe(host, { childList: true, subtree: true })

    const root = createRoot(host)
    root.render(<PosterImage src="/poster/1" alt="Dune" />)
    // Espera condicionada y, después, margen para un posible reinicio tardío.
    await vi.waitFor(() => expect(imagen()?.className).toContain('loaded'), { timeout: 3000 })
    await new Promise((resolve) => setTimeout(resolve, 100))

    expect(imagen()!.className).toContain('loaded')
    root.unmount()
  })
})
