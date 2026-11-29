// @vitest-environment node
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

const root = resolve(__dirname, '../..')

describe('src/types/api.ts (hallazgo 96)', () => {
  it('está generado a partir del openapi.json actual', () => {
    expect(() =>
      execFileSync(
        resolve(root, 'node_modules/.bin/openapi-typescript'),
        ['../openapi.json', '-o', 'src/types/api.ts', '--check'],
        { cwd: root, stdio: 'pipe' },
      ),
    ).not.toThrow()
  }, 30_000)
})
