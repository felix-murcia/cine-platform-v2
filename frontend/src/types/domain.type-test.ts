/**
 * Pruebas de tipos del dominio. No se ejecutan: las valida `tsc --noEmit`
 * (script `npm run typecheck`). Cada `@ts-expect-error` falla si deja de
 * haber error, así que un campo mal escrito rompe el build.
 */
import type { Comment, Movie, User } from './domain'

const movie: Movie = {
  id: 'm-1',
  title: 'Dune',
  filename: 'dune.mkv',
  path: '/media/dune.mkv',
  is_optimized: false,
  metadata_source: 'local',
  has_poster: false,
}

const comment: Comment = {
  id: 'c-1',
  movie_id: 'm-1',
  user_id: 'u-1',
  username: 'ana',
  comment_text: 'Buena',
  is_edited: false,
  is_hidden: false,
  is_reported: false,
  is_spoiler: false,
  movie_title: 'Dune',
  likes_count: 0,
}

const user: User = {
  id: 'u-1',
  email: 'ana@example.com',
  username: 'ana',
  role: 'user',
}

// @ts-expect-error el campo del backend es `comment_text`, no `text`
const textoIncorrecto: string = comment.text

// @ts-expect-error `Movie` exige id
const sinId: Movie = { title: 'Dune', filename: 'd.mkv', path: '/d', is_optimized: false, metadata_source: 'local' }

// @ts-expect-error `User` no tiene `password`
const conPassword: User = { ...user, password: 'x' }

export { movie, comment, user, textoIncorrecto, sinId, conPassword }
