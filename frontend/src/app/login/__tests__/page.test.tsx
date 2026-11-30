import { render, screen } from '@testing-library/react'
import { beforeAll, describe, expect, it, vi } from 'vitest'
import LoginPage from '../page'

describe('LoginPage', () => {
  // jsdom no implementa canvas; el fondo es decorativo.
  beforeAll(() => {
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  })

  it.each([
    ['login_failed', 'No se ha podido iniciar sesión. Inténtalo de nuevo.'],
    ['inactive', 'Tu cuenta está desactivada. Contacta con el administrador.'],
    ['<script>', 'No se ha podido iniciar sesión. Inténtalo de nuevo.'],
  ])('explica el error %s sin mostrar su valor', (error, message) => {
    render(<LoginPage searchParams={{ error }} />)

    expect(screen.getByRole('alert')).toHaveTextContent(message)
    expect(screen.queryByText(error, { exact: false })).not.toBeInTheDocument()
  })

  it('no muestra ningún aviso sin error', () => {
    render(<LoginPage searchParams={{}} />)

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})
