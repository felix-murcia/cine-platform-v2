import { describe, expect, it } from 'vitest'
import { mainCast } from './cast'

describe('mainCast', () => {
  it('deja los cuatro primeros nombres, sin espacios ni huecos', () => {
    expect(mainCast(' Ana, Beto,, Carla ,Dani, Eva')).toEqual(['Ana', 'Beto', 'Carla', 'Dani'])
  })

  it('sin reparto devuelve una lista vacía', () => {
    expect(mainCast(null)).toEqual([])
  })
})
