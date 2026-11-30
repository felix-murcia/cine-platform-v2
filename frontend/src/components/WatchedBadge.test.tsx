import { readFileSync } from 'node:fs'
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { WatchedBadge } from './WatchedBadge'

describe('WatchedBadge', () => {
  it('renders nothing when not watched', () => {
    render(<WatchedBadge isWatched={false} />)
    expect(screen.queryByTestId('watched-badge')).not.toBeInTheDocument()
  })

  it('renders watched badge when watched', () => {
    render(<WatchedBadge isWatched={true} />)
    const badge = screen.getByTestId('watched-badge')
    expect(badge).toBeInTheDocument()
    expect(badge).toHaveAccessibleName('Vista')
  })

  it('renders compact variant', () => {
    render(<WatchedBadge isWatched={true} variant="compact" />)
    expect(screen.getByTestId('watched-badge')).toBeInTheDocument()
    expect(screen.getByTestId('watched-badge')).toHaveAccessibleName('Vista')
  })

  it('renders default variant', () => {
    render(<WatchedBadge isWatched={true} variant="default" />)
    expect(screen.getByTestId('watched-badge')).toBeInTheDocument()
    expect(screen.getByTestId('watched-badge')).toHaveAccessibleName('Vista')
  })

  it('shows a check icon instead of text', () => {
    render(<WatchedBadge isWatched={true} />)
    const badge = screen.getByTestId('watched-badge')
    expect(badge.querySelector('svg')).toBeInTheDocument()
    expect(badge).toHaveTextContent('')
  })

  it('sits at the top left of the poster', () => {
    const css = readFileSync('src/components/WatchedBadge.module.css', 'utf8')
    const rule = css.match(/\.badge\s*\{([^}]*)\}/)?.[1] ?? ''
    expect(rule).toMatch(/\btop:/)
    expect(rule).toMatch(/\bleft:/)
    expect(rule).not.toMatch(/\b(bottom|right):/)
  })
})
