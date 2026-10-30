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

  it('renderiza <video> con preload="none", poster y controles', () => {
    render(
      <VideoPlayer streamUrl="/stream/movie/1.m3u8" poster="/poster.jpg" />
    )
    const video = screen.getByTestId('video-player')
    expect(video).toHaveAttribute('preload', 'none')
    expect(video).toHaveAttribute('poster', '/poster.jpg')
    expect(video).toHaveAttribute('controls')
    const source = video.querySelector('source')
    expect(source).toHaveAttribute('src', '/stream/movie/1.m3u8')
    expect(source).toHaveAttribute('type', 'application/x-mpegURL')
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

    const video = screen.getByTestId('video-player')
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
          user_id: 'user-1',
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
})
