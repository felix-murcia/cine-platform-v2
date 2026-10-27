"use client"

interface VideoPlayerProps {
  streamUrl: string
  poster?: string | null
}

export function VideoPlayer({ streamUrl, poster }: VideoPlayerProps) {
  return (
    <div className="bg-black w-full aspect-video flex items-center justify-center">
      <video
        data-testid="video-player"
        preload="none"
        poster={poster || undefined}
        controls
        className="w-full h-full"
      >
        <source src={streamUrl} type="application/x-mpegURL" />
        Tu navegador no soporta la reproducción de video.
      </video>
    </div>
  )
}
