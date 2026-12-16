import { describe, expect, it } from 'vitest'
import { dayKey, fmtDuration, mapsDirections, mapsEmbed, mmss } from '../format'

describe('format helpers', () => {
  it('formats the hold countdown', () => {
    expect(mmss(120)).toBe('2:00')
    expect(mmss(61.2)).toBe('1:02')
    expect(mmss(-5)).toBe('0:00')
  })
  it('formats durations', () => {
    expect(fmtDuration(142)).toBe('2h 22m')
  })
  it('builds Google Maps links from venue coordinates', () => {
    const v = { lat: 12.9, lng: 77.6 }
    expect(mapsEmbed(v)).toContain('q=12.9,77.6')
    expect(mapsDirections(v)).toContain('destination=12.9,77.6')
  })
  it('keys days in local time', () => {
    const d = new Date(2026, 0, 5, 23, 30)
    expect(dayKey(d.toISOString())).toBe('2026-01-05')
  })
})
