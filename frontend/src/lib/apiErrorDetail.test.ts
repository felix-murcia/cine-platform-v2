import { describe, it, expect } from 'vitest'
import { apiErrorDetail } from './apiErrorDetail'

describe('apiErrorDetail', () => {
  it('extrae detail y descarta lo que no lo trae', () => {
    expect(apiErrorDetail(new Error('API error 403: {"detail":"No descubierto"}'))).toBe('No descubierto')
    for (const error of [new Error('red'), new Error('API error 500: {roto}'), new Error('API error 422: {"detail":[]}'), 'x']) {
      expect(apiErrorDetail(error)).toBeNull()
    }
  })
})
