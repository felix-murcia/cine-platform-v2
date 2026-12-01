"use client";

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';

interface StreamSource {
  stream_url: string;
  movie_id: string;
  title: string;
  poster?: string | null;
  progress?: {
    position: number;
    duration: number;
    is_completed: boolean;
    can_resume: boolean;
  } | null;
}

/**
 * Resuelve la fuente de reproduccion de una pelicula.
 *
 * Llama al endpoint de emision GET /player/stream/movie/{id} que devuelve
 * la URL firmada (stream_url) para el <video>. No envia user_id en la
 * query: el backend lo toma de la sesion (cookie httpOnly), regla Fase 5b.
 */
export function useStreamSource(movieId: string) {
  return useQuery({
    queryKey: ['stream', movieId],
    queryFn: async () => {
      return apiClient.get<StreamSource>(`/player/stream/movie/${movieId}`);
    },
    enabled: !!movieId,
    // La posición de reanudación cambia al ver: no se reutiliza al volver.
    gcTime: 0,
  });
}
