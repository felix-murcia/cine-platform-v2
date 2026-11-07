import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { VideoPlayer } from '@/components/VideoPlayer'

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

  it('no registra progreso cuando no hay usuario autenticado ni mediaId', () => {
    render(<VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />)

    const video = screen.getByTestId('video-player')
    fireEvent.pause(video)

    expect(mockPost).not.toHaveBeenCalled()
  })

  it('no llama al auto-sync al montar (solo al pulsar CC)', () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    expect(mockPost).not.toHaveBeenCalledWith(
      expect.stringContaining('/subtitles/auto-sync')
    )
  })

  it('llama al auto-sync y inserta el track al pulsar CC', async () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    const ccButton = screen.getByRole('button', { name: 'CC' })
    fireEvent.click(ccButton)

    await vi.waitFor(() => {
      expect(mockPost).toHaveBeenCalledWith(
        '/stream/movie/movie-1/subtitles/auto-sync?lang=es&token=tok'
      )
    })

    await vi.waitFor(() => {
      const video = screen.getByTestId('video-player')
      const track = video.querySelector('track[kind="subtitles"]')
      expect(track).toBeInTheDocument()
    })

    const video = screen.getByTestId('video-player')
    const track = video.querySelector('track[kind="subtitles"]')
    expect(track!.getAttribute('src')).toContain('cb=1')
    expect(track!.getAttribute('src')).toContain('token=tok')
  })

  it('los subtítulos empiezan deshabilitados y el botón CC existe', () => {
    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    const ccButton = screen.getByRole('button', { name: 'CC' })
    expect(ccButton).toHaveAttribute('aria-pressed', 'false')
  })

  it('el botón CC se deshabilita mientras se sincroniza', () => {
    mockPost.mockImplementation(() => new Promise(resolve => setTimeout(resolve, 200)))

    render(
      <VideoPlayer
        streamUrl="/stream/movie/movie-1?token=tok"
        poster="/poster.jpg"
        mediaId="movie-1"
        mediaType="movie"
      />
    )

    const ccButton = screen.getByRole('button', { name: 'CC' })
    fireEvent.click(ccButton)

    expect(ccButton).toHaveAttribute('disabled', '')
  })
})
