import { Episode } from '@/components/SerieDetailClient'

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
      className={`px-6 py-3 rounded-lg border transition-all duration-200 ${selected
        ? 'bg-[#00E5FF] text-[#0B0E14] border-[#00E5FF] font-bold'
        : 'bg-[#151A24] text-white border-gray-700 hover:border-[#00E5FF]'}`}
    >
      <div className="text-lg font-bold">{`Temporada ${season}`}</div>
      <div className="text-xs opacity-80">{`${episodeCount} episodio${episodeCount !== 1 ? 's' : ''}`}</div>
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
      className="flex flex-row gap-4 mb-6 overflow-x-auto pb-2"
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
