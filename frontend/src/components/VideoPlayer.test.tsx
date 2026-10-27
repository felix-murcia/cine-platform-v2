import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { VideoPlayer } from '@/components/VideoPlayer'

describe('VideoPlayer', () => {
  beforeEach(() => {
    vi.clearAllMocks()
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
    // play() está disponible y no se ha llamado automáticamente
    expect(typeof video.play).toBe('function')
    expect(playSpy).not.toHaveBeenCalled()
  })
})
