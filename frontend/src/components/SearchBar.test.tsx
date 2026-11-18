import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { SearchBar } from '@/components/SearchBar'

describe('SearchBar', () => {
  it('renderiza input de búsqueda con placeholder', () => {
    render(<SearchBar value="" onChange={vi.fn()} onSubmit={vi.fn()} placeholder="Buscar..." />)
    expect(screen.getByPlaceholderText('Buscar...')).toBeInTheDocument()
  })

  it('llama a onChange al escribir', () => {
    const onChange = vi.fn()
    render(<SearchBar value="" onChange={onChange} onSubmit={vi.fn()} />)
    const input = screen.getByPlaceholderText('Buscar...')
    fireEvent.change(input, { target: { value: 'matrix' } })
    expect(onChange).toHaveBeenCalledWith('matrix')
  })

  it('llama a onSubmit al enviar formulario', () => {
    const onSubmit = vi.fn()
    const { container } = render(<SearchBar value="matrix" onChange={vi.fn()} onSubmit={onSubmit} />)
    const form = container.querySelector('form')
    fireEvent.submit(form!)
    expect(onSubmit).toHaveBeenCalled()
  })
})