import { describe, it, expect } from 'vitest'
import { dateBadgeLabel, languageBadge } from './mediaLabels'

const NOW = new Date('2026-11-05T12:00:00')

function daysAgo(days: number): string {
  const date = new Date(NOW)
  date.setDate(date.getDate() - days)
  return date.toISOString()
}

describe('dateBadgeLabel', () => {
  it('muestra HOY para contenido añadido el mismo día', () => {
    expect(dateBadgeLabel(daysAgo(0), NOW)).toEqual({ text: 'HOY', className: 'hoy' })
  })

  it('muestra AYER para contenido añadido el día anterior', () => {
    expect(dateBadgeLabel(daysAgo(1), NOW)).toEqual({ text: 'AYER', className: 'ayer' })
  })

  it('muestra HACE N DÍAS hasta una semana', () => {
    expect(dateBadgeLabel(daysAgo(3), NOW)).toEqual({
      text: 'HACE 3 DÍAS',
      className: 'semana',
    })
    expect(dateBadgeLabel(daysAgo(7), NOW)).toEqual({
      text: 'HACE 7 DÍAS',
      className: 'semana',
    })
  })

  it('no muestra badge cuando han pasado más de 7 días', () => {
    expect(dateBadgeLabel(daysAgo(8), NOW)).toBeNull()
  })

  it('cuenta días naturales, no horas', () => {
    const todayEarly = new Date('2026-11-05T00:30:00').toISOString()
    expect(dateBadgeLabel(todayEarly, NOW)).toEqual({ text: 'HOY', className: 'hoy' })
  })

  it('devuelve null sin fecha o con fecha inválida', () => {
    expect(dateBadgeLabel(null, NOW)).toBeNull()
    expect(dateBadgeLabel('', NOW)).toBeNull()
    expect(dateBadgeLabel('no-es-fecha', NOW)).toBeNull()
  })
})

describe('languageBadge', () => {
  it('normaliza español', () => {
    expect(languageBadge('Spanish')).toEqual({ text: 'Español', className: 'lang-es' })
    expect(languageBadge('Español')).toEqual({ text: 'Español', className: 'lang-es' })
    expect(languageBadge('Castellano')).toEqual({ text: 'Español', className: 'lang-es' })
  })

  it('normaliza inglés', () => {
    expect(languageBadge('English')).toEqual({ text: 'Inglés', className: 'lang-en' })
    expect(languageBadge('Inglés')).toEqual({ text: 'Inglés', className: 'lang-en' })
  })

  it('usa el primer idioma cuando no es español ni inglés', () => {
    expect(languageBadge('French, German')).toEqual({
      text: 'French',
      className: 'lang-other',
    })
  })

  it('prioriza inglés si aparece junto a otro idioma, como el legacy', () => {
    expect(languageBadge('French, English')).toEqual({
      text: 'Inglés',
      className: 'lang-en',
    })
  })

  it('devuelve null sin idioma', () => {
    expect(languageBadge(null)).toBeNull()
    expect(languageBadge('')).toBeNull()
  })
})
