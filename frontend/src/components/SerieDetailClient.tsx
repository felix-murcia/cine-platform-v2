"use client";

import Link from "next/link";
import { useState } from "react";
import { CastRow, Synopsis } from "@/components/MediaDetails";
import { TrailerStage } from "@/components/TrailerStage";
import { mainCast } from "@/lib/cast";

export interface Episode {
  id: string;
  title: string;
  season: number;
  episode_number: number;
  duration?: number | null;
}

export interface Serie {
  id: string;
  name: string;
  poster?: string | null;
  year_start?: number | null;
  year_end?: number | null;
  genre?: string | null;
  plot?: string | null;
  creator?: string | null;
  actors?: string | null;
  imdb_rating?: number | null;
  total_seasons?: number | null;
  trailer_url?: string | null;
  episodes?: Episode[];
}

interface Season {
  number: number;
  episodes: Episode[];
}

function groupBySeason(episodes: Episode[]): Season[] {
  const grouped = new Map<number, Episode[]>();
  for (const episode of episodes) {
    grouped.set(episode.season, [...(grouped.get(episode.season) ?? []), episode]);
  }
  return Array.from(grouped.entries())
    .map(([number, list]) => ({
      number,
      episodes: list.sort((a, b) => a.episode_number - b.episode_number),
    }))
    .sort((a, b) => a.number - b.number);
}

export default function SerieDetailClient({ initialSerie: serie }: { initialSerie: Serie }) {
  const seasons = groupBySeason(serie.episodes ?? []);
  const [selected, setSelected] = useState<number | null>(null);
  const openSeason = seasons.find((season) => season.number === selected);

  const years = [serie.year_start, serie.year_end].filter(Boolean).join("–");
  const genres = (serie.genre ?? "").split(",").map((g) => g.trim()).filter(Boolean);
  const actors = mainCast(serie.actors);

  return (
    <div className="play-container">
      <Link href="/catalog" className="play-back">
        ← Catálogo
      </Link>

      <header className="movie-header">
        <h1>{serie.name}</h1>
        <div className="movie-meta movie-meta--title">
          {years && <span className="meta-item">{years}</span>}
          {serie.total_seasons && (
            <span className="meta-item">
              {serie.total_seasons} {serie.total_seasons === 1 ? "temporada" : "temporadas"}
            </span>
          )}
          {serie.imdb_rating && (
            <span className="meta-item rating">★ {serie.imdb_rating.toFixed(1)}</span>
          )}
        </div>
      </header>

      <section className="video-section">
        <TrailerStage
          trailerUrl={serie.trailer_url}
          poster={serie.poster || "/images/default.avif"}
          title={serie.name}
        />
      </section>

      {seasons.length > 0 && (
        <section className="seasons">
          <h2 className="cast-title">Temporadas</h2>
          <div className="season-tabs">
            {seasons.map((season) => (
              <button
                key={season.number}
                type="button"
                className="season-tab"
                aria-expanded={season === openSeason}
                onClick={() => setSelected(season === openSeason ? null : season.number)}
              >
                <span>Temporada {season.number}</span>
                <small>{season.episodes.length} episodios</small>
              </button>
            ))}
          </div>
          {openSeason && (
            <ul className="episode-list">
              {openSeason.episodes.map((episode) => (
                <li key={episode.id}>
                  <Link href={`/series/${serie.id}/episodes/${episode.id}`} className="episode-link">
                    <span className="episode-title">Capítulo {episode.episode_number}</span>
                    {episode.duration && (
                      <span className="episode-duration">{episode.duration} min</span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      <section className="movie-info">
        {serie.plot && <Synopsis text={serie.plot} />}

        {genres.length > 0 && (
          <div className="genres">
            {genres.map((g) => (
              <span key={g} className="genre-tag">{g}</span>
            ))}
          </div>
        )}

        {actors.length > 0 && <CastRow names={actors} />}
      </section>
    </div>
  );
}
