import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import ProposePage from '@/app/(public)/propose/page'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
  },
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

const mockUser = {
  id: 'u1',
  email: 'ana@ejemplo.com',
  username: 'ana',
  role: 'user',
  avatar_url: null,
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useAuthStore).mockImplementation((selector?: any) => {
    const state = { user: mockUser, isLoading: false, logout: vi.fn() }
    return selector ? selector(state) : state
  })
})

describe('ProposePage', () => {
  it('muestra el título Proponer y el área de texto', () => {
    render(<ProposePage />)

    expect(
      screen.getByRole('heading', { level: 1, name: /proponer una película/i })
    ).toBeInTheDocument()
    expect(screen.getByRole('textbox')).toBeInTheDocument()
  })

  it('habilita el botón aunque no haya título (la validación muestra alerta)', () => {
    render(<ProposePage />)

    const button = screen.getByRole('button', { name: /enviar propuesta/i })
    expect(button).not.toBeDisabled()
  })

  it('envía la propuesta al pulsar enviar', async () => {
    ;(apiClient.post as any).mockResolvedValueOnce({
      data: { success: true, created: 2 },
    })

    render(<ProposePage />)

    const textarea = screen.getByRole('textbox')
    const button = screen.getByRole('button', { name: /enviar propuesta/i })

    fireEvent.change(textarea, { target: { value: 'La Casa de Papel\nBreaking Bad' } })
    fireEvent.click(button)

    await new Promise(resolve => setTimeout(resolve, 100))
    expect(apiClient.post).toHaveBeenCalledWith('/api/propuestas', {
      titulos: ['La Casa de Papel', 'Breaking Bad'],
    })
  })

  it('muestra alerta al enviar sin títulos', () => {
    render(<ProposePage />)

    const button = screen.getByRole('button', { name: /enviar propuesta/i })
    fireEvent.click(button)

    expect(screen.getByRole('alert')).toHaveTextContent(
      /al menos un título es requerido/i
    )
  })
})
