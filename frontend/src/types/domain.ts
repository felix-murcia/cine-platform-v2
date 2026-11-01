/**
 * Tipos de dominio del frontend derivados del OpenAPI del backend.
 *
 * `src/types/api.ts` es generado: no editarlo a mano. Regenerar con
 * `npm run types:api` tras cambiar el esquema del backend
 * (`python3 scripts/export_openapi.py` en la raíz del repo).
 *
 * Estos alias existen para que los componentes no declaren a mano la forma de
 * la API. Antes cada componente tenía su propia interfaz y eso ya provocó un
 * bug real (`Comment.text` frente a `comment_text`).
 */
import type { components } from './api'

type Schemas = components['schemas']

/**
 * Los esquemas de salida declaran `id` como opcional porque heredan el campo
 * con valor por defecto. Un recurso leído siempre trae identificador, así que
 * se estrecha aquí en lugar de arrastrar `id?: string | null` por toda la UI.
 */
export type Movie = Schemas['MovieOut'] & { id: string }

export type MoviePage = Omit<Schemas['MoviePage'], 'items'> & {
  items: Movie[]
}

export type Comment = Schemas['CommentOut'] & { id: string }

export type CommentPage = Omit<Schemas['CommentPage'], 'items'> & {
  items: Comment[]
}

/**
 * Subconjunto de `UserOut` que consume el frontend: la sesión y el perfil.
 * Evita exigir campos que la UI no usa (`is_active`, `last_login`, ...).
 */
export type User = Pick<
  Schemas['UserOut'],
  'email' | 'username' | 'role' | 'avatar_url' | 'created_at' | 'last_login'
> & { id: string }
