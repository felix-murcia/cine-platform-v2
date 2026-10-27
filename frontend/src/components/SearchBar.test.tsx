import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { SearchBar } from '@/components/SearchBar'

beforeEach(() => {
  vi.clearAllMocks()
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('SearchBar', () => {
  it('renderiza input de búsqueda', () => {
    render(<SearchBar />)
    expect(screen.getByPlaceholderText(/buscar películas/i)).toBeInTheDocument()
  })

  it('llama a onResults tras debounce de 400ms', () => {
    const onResults = vi.fn()
    render(<SearchBar onResults={onResults} />)
    const input = screen.getByPlaceholderText(/buscar películas/i)
    fireEvent.change(input, { target: { value: 'matrix' } })

    // No debe llamar inmediatamente
    expect(onResults).not.toHaveBeenCalled()

    // Avanzar timers 400ms
    vi.advanceTimersByTime(400)

    expect(onResults).toHaveBeenCalledWith('matrix')
  })

  it('no llama a onResults con query vacío', () => {
    const onResults = vi.fn()
    render(<SearchBar onResults={onResults} />)
    const input = screen.getByPlaceholderText(/buscar películas/i)
    fireEvent.change(input, { target: { value: 'matrix' } })
    fireEvent.change(input, { target: { value: '' } })
    vi.advanceTimersByTime(400)

    expect(onResults).not.toHaveBeenCalled()
  })
})
