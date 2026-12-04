import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { VideoPlayer } from './VideoPlayer'

vi.mock('./WatchedToggle', () => ({ WatchedToggle: () => null }))
vi.mock('./LikeButton', () => ({ LikeButton: () => null }))
vi.mock('./WatchlistButton', () => ({ WatchlistButton: () => null }))
vi.mock('@/lib/api', () => ({ apiClient: { get: vi.fn(), post: vi.fn(() => Promise.resolve()) } }))

const trailer = 'https://www.youtube.com/watch?v=abc123'
const play = vi.fn(() => Promise.resolve())
const pause = vi.fn()
const requestFullscreen = vi.fn(() => Promise.resolve())

const montar = (props: { trailerUrl?: string | null; initialTime?: number } = {}) =>
  render(<VideoPlayer cinema streamUrl="/s?token=t" mediaId="m1" title="Matrix" trailerUrl={trailer} {...props} />)

const abrir = () => fireEvent.click(screen.getByRole('button', { name: 'Reproducir película' }))
const capa = () => screen.getByTestId('cinema-layer')
const atras = () => act(() => void window.dispatchEvent(new PopStateEvent('popstate')))

describe('película en modo cine', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(play)
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(pause)
    vi.spyOn(window.history, 'back').mockImplementation(() => {})
    HTMLElement.prototype.requestFullscreen = requestFullscreen
    window.history.replaceState({ previo: true }, '')
  })
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('muestra el tráiler en la ficha, con atribución, y la película oculta', () => {
    montar()

    expect(screen.getByTitle('Tráiler de Matrix').getAttribute('src')).toContain('/abc123')
    expect(screen.getByText(/TMDB/)).toBeTruthy()
    expect(capa().hidden).toBe(true)
    expect(screen.queryByRole('button', { name: 'Tráiler' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Subtítulos' })).toBeNull()
  })

  it('sin tráiler muestra el póster', () => {
    montar({ trailerUrl: null })

    expect(screen.getByRole('img', { name: 'Matrix' })).toBeTruthy()
    expect(screen.queryByTitle('Tráiler de Matrix')).toBeNull()
  })

  it('reproduce a pantalla completa, quita el tráiler y conserva el estado del historial', () => {
    montar()
    abrir()

    expect(capa().hidden).toBe(false)
    expect(requestFullscreen).toHaveBeenCalled()
    expect(play).toHaveBeenCalled()
    expect(screen.queryByTitle('Tráiler de Matrix')).toBeNull()
    expect(window.history.state).toEqual({ previo: true, cinema: true })
    expect(screen.getByRole('button', { name: 'Subtítulos' })).toBeTruthy()
  })

  it('atrás pausa y devuelve a la ficha', () => {
    montar()
    abrir()
    atras()

    expect(pause).toHaveBeenCalled()
    expect(capa().hidden).toBe(true)
    expect(screen.getByTitle('Tráiler de Matrix')).toBeTruthy()
  })

  it.each([
    ['el botón Volver', () => fireEvent.click(screen.getByRole('button', { name: 'Volver' }))],
    ['salir de pantalla completa', () => act(() => void document.dispatchEvent(new Event('fullscreenchange')))],
    ['terminar la película', () => fireEvent.ended(screen.getByTestId('video-player'))],
  ])('%s retrocede en el historial', (_, salir) => {
    montar()
    abrir()
    salir()

    expect(window.history.back).toHaveBeenCalled()
  })

  it('a medias pregunta antes de reproducir y vuelve a preguntar al reabrir', () => {
    montar({ initialTime: 125 })
    abrir()
    expect(play).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Continuar' }))
    const video = screen.getByTestId('video-player') as HTMLVideoElement
    expect(video.currentTime).toBe(125)
    expect(play).toHaveBeenCalled()

    video.currentTime = 300
    atras()
    abrir()
    expect(screen.getByRole('dialog').textContent).toContain('5:00')
  })

  it('gira a horizontal al reproducir y lo libera al volver', async () => {
    const lock = vi.fn(() => Promise.resolve())
    const unlock = vi.fn()
    Object.defineProperty(window.screen, 'orientation', {
      configurable: true,
      value: { lock, unlock },
    })
    montar()
    await act(async () => abrir())

    expect(lock).toHaveBeenCalledWith('landscape')

    atras()
    expect(unlock).toHaveBeenCalled()
  })

  it('Volver y Subtítulos se ocultan al reproducir y reaparecen al tocar', () => {
    vi.useFakeTimers()
    montar()
    abrir()
    const video = screen.getByTestId('video-player')
    const barra = screen.getByTestId('cinema-top')
    const pasan = () => act(() => void vi.advanceTimersByTime(3000))

    pasan()
    expect(barra.className).not.toContain('faded') // en pausa se quedan

    fireEvent.playing(video)
    pasan()
    expect(barra.className).toContain('faded')

    fireEvent.pointerDown(video)
    expect(barra.className).not.toContain('faded')
    pasan()
    expect(barra.className).toContain('faded')

    fireEvent.pause(video)
    expect(barra.className).not.toContain('faded')
    vi.useRealTimers()
  })

  it('no se ocultan con el panel de subtítulos abierto', () => {
    vi.useFakeTimers()
    montar()
    abrir()
    fireEvent.playing(screen.getByTestId('video-player'))
    fireEvent.click(screen.getByRole('button', { name: 'Subtítulos' }))
    act(() => void vi.advanceTimersByTime(3000))

    expect(screen.getByTestId('cinema-top').className).not.toContain('faded')
    vi.useRealTimers()
  })
})
