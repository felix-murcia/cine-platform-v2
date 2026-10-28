"use client";

import { useQuery } from '@tanstack/react-query';
import { apiClient } from '@/lib/api';

interface Serie {
  id: string;
  name: string;
  poster?: string | null;
  year_start?: number | null;
  year_end?: number | null;
  genre?: string | null;
  plot?: string | null;
  creator?: string | null;
  total_seasons?: number | null;
  episodes?: Array<{
    id: string;
    title: string;
    season: number;
    episode_number: number;
    duration?: number | null;
  }>;
}

interface SeriePageProps {
  params: { id: string };
}

export function useSerie(serieId: string) {
  return useQuery({
    queryKey: ['serie', serieId],
    queryFn: async () => {
      return apiClient.get<Serie>(`/catalog/series/${serieId}`);
    },
    enabled: !!serieId,
  });
}
