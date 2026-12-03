import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { VideoPlayer } from '@/components/VideoPlayer'

vi.mock('./WatchedToggle', () => ({
  WatchedToggle: ({ saved }: { saved?: { is_completed: boolean } }) => (
    <span>{saved?.is_completed ? 'marcada' : 'sin marcar'}</span>
  ),
}))
vi.mock('@/lib/api', () => ({
  apiClient: {
    post: vi.fn(),
  },
}))
vi.mock('@/stores/authStore', () => ({
  useAuthStore: vi.fn(),
}))

import { apiClient } from '@/lib/api'
import { useAuthStore } from '@/stores/authStore'

const mockPost = vi.mocked(apiClient.post)
const mockUseAuthStore = vi.mocked(useAuthStore)

const mockUser = { id: 'user-1', email: 'a@b.c', username: 'ana', role: 'user' }

describe('VideoPlayer', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockPost.mockResolvedValue(undefined)
    mockUseAuthStore.mockImplementation((selector?: any) => {
      const state = {
        user: mockUser,
        token: 'tok',
        isAuthenticated: true,
        isLoading: false,
        login: vi.fn(),
        logout: vi.fn(),
        setLoading: vi.fn(),
      }
      return selector ? selector(state) : state
    })
    mockUseAuthStore.getState = () => ({
      user: mockUser,
      token: 'tok',
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
      setLoading: vi.fn(),
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renderiza <video> con preload="metadata", poster y controles', () => {
    render(
      <VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />
    )
    const video = screen.getByTestId('video-player')
    expect(video).toHaveAttribute('preload', 'metadata')
    expect(video).toHaveAttribute('poster', '/poster.jpg')
    expect(video).toHaveAttribute('controls')
    const source = video.querySelector('source')
    expect(source).toHaveAttribute('src', '/stream/movie/1.m3u8')
    expect(source).toHaveAttribute('type', 'video/mp4')
  })

  it('no llama a play() automáticamente al montarse', () => {
    const playSpy = vi.spyOn(HTMLMediaElement.prototype, 'play')
    playSpy.mockImplementation(() => Promise.resolve())

    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    expect(playSpy).not.toHaveBeenCalled()
  })

  it('expone el método play() del video para reproducción por interacción de usuario', () => {
    const playSpy = vi.spyOn(HTMLMediaElement.prototype, 'play')
    playSpy.mockImplementation(() => Promise.resolve())

    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    const video = screen.getByTestId('video-player') as HTMLVideoElement
    expect(typeof video.play).toBe('function')
    expect(playSpy).not.toHaveBeenCalled()
  })

  it('registra progreso al pausar la reproducción', async () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/1.m3u8"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    const video = screen.getByTestId('video-player')
    fireEvent.pause(video)

    await vi.waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/player/progress',
        expect.objectContaining({
          media_type: 'movie',
          media_id: 'movie-1',
        })
      )
    })
  })

  it('guarda el progreso mientras se reproduce, sin esperar a la pausa', () => {
    vi.useFakeTimers()
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" mediaId="movie-1" mediaType="movie" />)
    const video = screen.getByTestId('video-player') as HTMLVideoElement

    // Como el navegador: varios timeupdate por segundo durante 7 s.
    for (let step = 1; step <= 28; step++) {
      video.currentTime = step / 4
      fireEvent.timeUpdate(video)
      vi.advanceTimersByTime(250)
    }

    const positions = mockPost.mock.calls
      .filter(([url]) => url === '/player/progress')
      .map(([, body]) => (body as { position: number }).position)
    expect(positions).toEqual([3, 6])
    vi.useRealTimers()
  })

  it('no registra progreso cuando no hay usuario autenticado ni mediaId', () => {
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    const video = screen.getByTestId('video-player')
    fireEvent.pause(video)

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('llama al auto-sync al montar con mediaId y token', () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    expect(mockPost).toHaveBeenCalledWith(
      '/stream/movie/movie-1/subtitles/auto-sync?lang=es&token=tok'
    )
  })

  it('no llama al auto-sync cuando no hay mediaId ni token', () => {
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    expect(mockPost).not.toHaveBeenCalledWith(
      expect.stringContaining('/subtitles/auto-sync')
    )
  })

  it('monta el track de subtítulos inmediatamente (cb=0) aunque el auto-sync aún no termine', async () => {
    // Hacer el auto-sync lento para verificar que el track se monta antes
    mockPost.mockImplementationOnce(
      () => new Promise(resolve => setTimeout(resolve, 200))
    )

    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    // El track debe estar montado inmediatamente con cb=0
    const video = screen.getByTestId('video-player')
    const track = video.querySelector('track[kind="subtitles"]')
    expect(track).toBeInTheDocument()
    expect(track!.getAttribute('src')).toContain('cb=0')
    expect(track!.getAttribute('src')).toContain('token=tok')

    // Después de que el auto-sync termine, el src se actualiza a cb=1
    await vi.waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/stream/movie/movie-1/subtitles/auto-sync?lang=es&token=tok'
      )
    })

    await vi.waitFor(() => {
      const updatedTrack = video.querySelector('track[kind="subtitles"]')
      expect(updatedTrack!.getAttribute('src')).toContain('cb=1')
    })
  })

  it('monta el track de subtítulos con cache-buster tras el auto-sync', async () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    await vi.waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/stream/movie/movie-1/subtitles/auto-sync?lang=es&token=tok'
      )
    })

    await vi.waitFor(() => {
      const video = screen.getByTestId('video-player')
      const track = video.querySelector('track[kind="subtitles"]')
      expect(track).toBeInTheDocument()
      expect(track!.getAttribute('src')).toContain('cb=1')
      expect(track!.getAttribute('src')).toContain('token=tok')
    })
  })

  it('no monta el track cuando no hay mediaId ni token', () => {
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    const video = screen.getByTestId('video-player')
    expect(video.querySelector('track[kind="subtitles"]')).toBeNull()
  })
})

describe('Doble toque (seek)', () => {
  let video: HTMLVideoElement
  let wrapper: HTMLElement

  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(1000)
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)
    video = screen.getByTestId('video-player') as HTMLVideoElement
    wrapper = screen.getByTestId('video-wrapper')
    Object.defineProperty(video, 'currentTime', {
      writable: true,
      configurable: true,
      value: 100,
    })
    Object.defineProperty(video, 'duration', {
      writable: true,
      configurable: true,
      value: 200,
    })
    vi.spyOn(video, 'getBoundingClientRect').mockReturnValue({
      width: 800,
      height: 450,
      left: 0,
      top: 0,
      right: 800,
      bottom: 450,
      x: 0,
      y: 0,
      toJSON: () => {},
    } as DOMRect)
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('doble toque en la mitad izquierda retrocede 5 segundos', () => {
    fireEvent.touchEnd(wrapper, { changedTouches: [{ clientX: 200 }] })
    vi.setSystemTime(1300) // 300 ms después (< 400 ms)
    fireEvent.touchEnd(wrapper, { changedTouches: [{ clientX: 200 }] })

    expect(video.currentTime).toBe(95)
  })

  it('doble toque en la mitad derecha avanza 15 segundos', () => {
    fireEvent.touchEnd(wrapper, { changedTouches: [{ clientX: 600 }] })
    vi.setSystemTime(1300)
    fireEvent.touchEnd(wrapper, { changedTouches: [{ clientX: 600 }] })

    expect(video.currentTime).toBe(115)
  })

  it('toque simple no modifica currentTime', () => {
    fireEvent.touchEnd(wrapper, { changedTouches: [{ clientX: 200 }] })
    expect(video.currentTime).toBe(100)
  })
})

describe('VideoPlayer: continuar viendo', () => {
  const play = vi.fn(() => Promise.resolve())

  beforeEach(() => {
    mockUseAuthStore.mockImplementation((selector?: any) => {
      const state = { user: mockUser }
      return selector ? selector(state as any) : (state as any)
    })
    play.mockClear()
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockImplementation(play)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  const video = () => screen.getByTestId('video-player') as HTMLVideoElement

  it('pregunta antes de reanudar, sin saltar por su cuenta', () => {
    render(<VideoPlayer streamUrl="/s.mp4" initialTime={3725} />)
    fireEvent.loadedMetadata(video())

    const dialog = screen.getByRole('dialog', { name: '¿Continuar viendo?' })
    expect(dialog).toHaveTextContent('Dejaste la película en 1:02:05')
    expect(video().currentTime).toBe(0)
    expect(play).not.toHaveBeenCalled()
  })

  it('«Continuar» reanuda donde se dejó', () => {
    render(<VideoPlayer streamUrl="/s.mp4" initialTime={95} />)

    fireEvent.click(screen.getByRole('button', { name: 'Continuar' }))

    expect(video().currentTime).toBe(95)
    expect(play).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('«Desde el principio» empieza en cero', () => {
    render(<VideoPlayer streamUrl="/s.mp4" initialTime={95} />)

    fireEvent.click(screen.getByRole('button', { name: 'Desde el principio' }))

    expect(video().currentTime).toBe(0)
    expect(play).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('no pregunta si no hay dónde reanudar', () => {
    render(<VideoPlayer streamUrl="/s.mp4" initialTime={0} />)

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('avisa al interruptor cuando el servidor la da por vista', async () => {
    mockPost.mockResolvedValue({ is_completed: true })
    render(<VideoPlayer streamUrl="/s" mediaId="m1" />)

    fireEvent.pause(screen.getByTestId('video-player'))

    expect(await screen.findByText('marcada')).toBeInTheDocument()
  })

  it('tras terminar, volver a verla no la marca desde el principio', () => {
    render(<VideoPlayer streamUrl="/s" mediaId="m1" />)
    const video = screen.getByTestId('video-player')

    fireEvent.ended(video)
    Object.defineProperty(video, 'currentTime', { value: 10, writable: true })
    fireEvent.timeUpdate(video)
    fireEvent.pause(video)

    expect(mockPost).toHaveBeenLastCalledWith(
      '/player/progress',
      expect.objectContaining({ is_completed: false }),
    )
  })
})
