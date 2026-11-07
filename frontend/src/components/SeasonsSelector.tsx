import { Episode } from '@/components/SerieDetail'

interface SeasonTabProps {
  season: number
  episodeCount: number
  selected: boolean
  onSelect: (season: number) => void
}

/** Pestaña individual de una temporada (estilo tab de streaming). */
function SeasonTab({ season, episodeCount, selected, onSelect }: SeasonTabProps) {
  return (
    <button
      onClick={() => onSelect(season)}
      aria-pressed={selected}
      className={`flex flex-col items-center gap-1 px-4 py-2 rounded-lg border text-sm transition-colors duration-200 ${selected
        ? 'border-cine-accent bg-cine-accent-10 text-cine-accent'
        : 'border-cine-secondary-10 bg-cine-secondary-5 text-cine-secondary-80 hover:bg-cine-secondary-10 hover:border-cine-secondary-20'}`}
    >
      <span className="font-semibold">Temporada {season}</span>
      <span className="text-xs text-cine-secondary-50">
        {`${episodeCount} episodio${episodeCount !== 1 ? 's' : ''}`}
      </span>
    </button>
  )
}

interface SeasonsSelectorProps {
  seasons: number[]
  episodesBySeason: Map<number, Episode[]>
  selectedSeason: number | null
  onSeasonSelect: (season: number) => void
}

/** Selector horizontal de temporadas (pestañas). Fila con scroll en móvil. */
export function SeasonsSelector({
  seasons,
  episodesBySeason,
  selectedSeason,
  onSeasonSelect,
}: SeasonsSelectorProps) {
  return (
    <div
      data-testid="seasons-selector"
      className="flex flex-row gap-2 overflow-x-auto pb-2"
      style={{ scrollbarWidth: 'none' }}
    >
      {seasons.map((s) => {
        const eps = episodesBySeason.get(s) ?? []
        return (
          <SeasonTab
            key={s}
            season={s}
            episodeCount={eps.length}
            selected={selectedSeason === s}
            onSelect={onSeasonSelect}
          />
        )
      })}
    </div>
  )
}
