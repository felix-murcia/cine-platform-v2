import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { FilterBar } from '@/components/FilterBar'

vi.mock('@/lib/api', () => ({
  apiClient: {
    get: vi.fn(),
  },
}))

import { apiClient } from '@/lib/api'

const mockGet = vi.mocked(apiClient.get)

beforeEach(() => {
  vi.clearAllMocks()
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('FilterBar', () => {
  it('renderiza filtros de género, año y optimizado', () => {
    const onFilterChange = vi.fn()
    render(<FilterBar onFilterChange={onFilterChange} />)

    expect(screen.getByLabelText(/género/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/año/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/solo optimizado/i)).toBeInTheDocument()
  })

  it('llama a onFilterChange al cambiar género', () => {
    const onFilterChange = vi.fn()
    render(<FilterBar onFilterChange={onFilterChange} />)
    const genreSelect = screen.getByLabelText(/género/i)
    fireEvent.change(genreSelect, { target: { value: 'Drama' } })

    expect(onFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ genre: 'Drama' })
    )
  })

  it('llama a onFilterChange al cambiar año', () => {
    const onFilterChange = vi.fn()
    render(<FilterBar onFilterChange={onFilterChange} />)
    const yearInput = screen.getByLabelText(/año/i)
    fireEvent.change(yearInput, { target: { value: '2023' } })

    expect(onFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ year: 2023 })
    )
  })

  it('llama a onFilterChange al marcar optimizado', () => {
    const onFilterChange = vi.fn()
    render(<FilterBar onFilterChange={onFilterChange} />)
    const checkbox = screen.getByLabelText(/solo optimizado/i)
    fireEvent.click(checkbox)

    expect(onFilterChange).toHaveBeenCalledWith(
      expect.objectContaining({ optimized_only: true })
    )
  })
})
