import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/lib/api'
import ProposePage from '@/app/(public)/propose/page'

vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
    get: vi.fn(),
    delete: vi.fn(),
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
  vi.mocked(apiClient.get).mockResolvedValue({ success: true, items: [] })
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
      success: true,
      created: 2,
    })

    render(<ProposePage />)

    const textarea = screen.getByRole('textbox')
    const button = screen.getByRole('button', { name: /enviar propuesta/i })

    fireEvent.change(textarea, { target: { value: 'La Casa de Papel\nBreaking Bad' } })
    fireEvent.click(button)

    expect(
      await screen.findByText('¡Propuesta enviada! Gracias.')
    ).toBeInTheDocument()
    expect(apiClient.post).toHaveBeenCalledWith('/proposals', {
      titulos: ['La Casa de Papel', 'Breaking Bad'],
    })
    expect(apiClient.get).toHaveBeenCalledTimes(2)
    expect(textarea).toHaveValue('')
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

const propuesta = (id: string, titulo: string, estado: string) => ({
  id,
  titulo,
  estado,
  notas_admin: estado === 'añadida' ? 'Ya está' : null,
  created_at: '2026-03-02T10:00:00+00:00',
})

describe('Mis propuestas', () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockResolvedValue({
      success: true,
      items: [
        propuesta('p1', 'Dune', 'añadida'),
        propuesta('p2', 'Heat', 'pendiente'),
      ],
    })
  })

  it('muestra fecha, estado y la nota del administrador', async () => {
    render(<ProposePage />)

    expect(await screen.findByText('Dune')).toBeInTheDocument()
    expect(apiClient.get).toHaveBeenCalledWith('/proposals')
    expect(screen.getByText('añadida')).toHaveAttribute('title', 'Ya está')
    expect(screen.getAllByText('2026-03-02')).toHaveLength(2)
  })

  it('solo permite eliminar las cerradas y las quita de la lista', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.mocked(apiClient.delete).mockResolvedValue(undefined)
    render(<ProposePage />)

    const button = await screen.findByRole('button', { name: 'Eliminar Dune' })
    expect(screen.queryByRole('button', { name: 'Eliminar Heat' })).toBeNull()
    fireEvent.click(button)

    await waitFor(() => expect(screen.queryByText('Dune')).toBeNull())
    expect(apiClient.delete).toHaveBeenCalledWith('/proposals/p1')
  })

  it('avisa si no se pueden cargar', async () => {
    vi.mocked(apiClient.get).mockRejectedValue(new Error('caído'))
    render(<ProposePage />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No se pudieron cargar tus propuestas'
    )
  })
})
