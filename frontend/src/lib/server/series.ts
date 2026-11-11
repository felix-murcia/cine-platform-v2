"use server";

export interface Serie {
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

const BACKEND_URL = process.env.BACKEND_URL || 'http://backend:5000';

async function fetchFromBackend<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${BACKEND_URL}${path}`, {
      headers: {
        'Content-Type': 'application/json',
      },
      cache: 'no-store',
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function getSerieServer(serieId: string): Promise<Serie | null> {
  return fetchFromBackend<Serie>(`/api/v1/catalog/series/${serieId}`);
}