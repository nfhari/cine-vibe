import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Poster from '../Poster'

describe('Poster', () => {
  it('generates a poster when there is no image', () => {
    render(<Poster title={{ name: 'Neon Monsoon', kind: 'movie', genres: ['Thriller'], accent: ['#f00', '#00f'] }} />)
    expect(screen.getByRole('img', { name: 'Neon Monsoon poster' })).toHaveTextContent('Neon Monsoon')
  })
})
