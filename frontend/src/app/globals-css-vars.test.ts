import { describe, it, expect } from 'vitest'
import { readFileSync } from 'fs'
import { join } from 'path'

describe('globals.css — variables del legacy no auto-referenciales', () => {
  const cssPath = join(process.cwd(), 'src/app/globals.css')
  const css = readFileSync(cssPath, 'utf8')

  it('no define ninguna variable --a-* como var(--a-*) (auto-referencial, invalida en CSS)', () => {
    const selfRef = css.match(/--a-[\w-]+:\s*var\(--a-/g)
    expect(selfRef).toBeNull()
  })

  it('define --a-bg, --a-surface, --a-border y --a-text-1 con valores concretos', () => {
    expect(css).toContain('--a-bg:')
    expect(css).toContain('--a-surface:')
    expect(css).toContain('--a-border:')
    expect(css).toContain('--a-text-1:')
    // Ninguna de estas lineas debe terminar con var(--a-...)
    const lines = css.split('\n').filter((l) => l.includes('--a-bg:') || l.includes('--a-surface:') || l.includes('--a-border:') || l.includes('--a-text-1:'))
    lines.forEach((line) => {
      expect(line).not.toMatch(/var\(--a-/)
    })
  })
})
