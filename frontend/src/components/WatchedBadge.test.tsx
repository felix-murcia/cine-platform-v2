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
    expect(badge).toHaveTextContent('Vista')
  })

  it('renders compact variant', () => {
    render(<WatchedBadge isWatched={true} variant="compact" />)
    expect(screen.getByTestId('watched-badge')).toBeInTheDocument()
    expect(screen.getByTestId('watched-badge')).toHaveTextContent('Vista')
  })

  it('renders default variant', () => {
    render(<WatchedBadge isWatched={true} variant="default" />)
    expect(screen.getByTestId('watched-badge')).toBeInTheDocument()
    expect(screen.getByTestId('watched-badge')).toHaveTextContent('Vista')
  })
})