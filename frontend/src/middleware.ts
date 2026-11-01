import { NextResponse, type NextRequest } from 'next/server'

/**
 * Proxy de desarrollo: reenvia las peticiones a /api/v1 al backend
 * (:5000) reenviando cookies de sesion y cabeceras de request/respuesta.
 *
 * Por qué existe:
 *  - frontend (:3001) y backend (:5000) son puertos distintos =>
 *    fetch cross-origin del navegador.
 *  - El navegador envia la cookie de sesion al proxy (mismo origen :3001),
 *    y el proxy la reenvia al backend. Esto permite que la sesion funcione
 *    entre puertos; localhost:3001 y :5000 son same-site (mismo dominio
 *    registrable localhost), así que SameSite=Lax ya envia la cookie en
 *    cross-origin mismo-sitio. El proxy no arregla un bloqueo de SameSite
 *    (no lo hay); garantiza que request body, response headers (X-Request-ID,
 *    Accept-Ranges, Content-Range) y cookies viajen correctamente a través
 *    de un mismo origen.
 *
 * Causas reales que se enmascaraban sin proxy:
 *  - request body no reenviado (POST/PUT/PATCH llegaban sin body → 422).
 *  - response headers descartados (X-Request-ID, Accept-Ranges, etc.).
 *  - history/page.tsx usaba useAuthStore.getState() sin suscripción, por lo
 *    la hidratación de sesión no se reflejaba en la UI.
 *
 * Alcance: solo desarrollo/E2E. En produccion, frontend y API deben
 * compartir dominio registrable (ADR-015) o usarse SameSite=None; Secure
 * con HTTPS.
 *
 * Cabeceras: se forward TODAS las cabeceras de request y response para no
 * romper observabilidad (X-Request-ID), streaming (Accept-Ranges,
 * Content-Range, 206) ni CSRF (X-CSRF-Token).
 *
 * Nota de mantenibilidad:
 *  - Este middleware existe SOLO en desarrollo/E2E. En produccion frontend
 *    y API comparten dominio registrable (ADR-015); no debe ir a prod.
 *  - Las cabeceras reenviadas son las que entran del navegador (request)
 *    y las que devuelve el backend (response), excepto hop-by-hop.
 *  - Si se añade una cabecera nueva al backend (p. ej. If-None-Match para
 *    cache, X-Stream-Token, etc.) y el E2E falla de forma confusa, revisar
 *    primero este middleware: es el primer filtro de todas las peticiones
 *    a /api/v1 y puede estar descartando la cabecera nueva.
 */
export async function middleware(request: NextRequest) {
  if (!request.nextUrl.pathname.startsWith('/api/v1')) {
    return NextResponse.next()
  }

  const backendBase = process.env.BACKEND_URL || 'http://localhost:5000'
  const backendUrl = new URL(request.nextUrl.pathname, backendBase)
  backendUrl.search = request.nextUrl.search

  // Forward todas las cabeceras de request (incluye cookie, x-csrf-token,
  // accept-range, origin, referer, etc.) excepto las que Next.js gestiona.
  const headers = new Headers()
  request.headers.forEach((value, key) => {
    // host, connection y content-length las gestiona fetch al crear el nuevo body.
    const lower = key.toLowerCase()
    if (lower === 'host' || lower === 'connection' || lower === 'content-length') {
      return
    }
    headers.set(key, value)
  })

  const init: RequestInit = {
    method: request.method,
    headers,
  }

  // Body: para peticiones con cuerpo (POST/PUT/PATCH/DELETE con body),
  // leer como texto y reenviar. DELETE sin body no lo necesita.
  if (request.method === 'POST' || request.method === 'PUT' || request.method === 'PATCH') {
    init.body = await request.text()
  } else if (request.method === 'DELETE') {
    const body = await request.text()
    if (body) {
      init.body = body
    }
  }

  const res = await fetch(backendUrl.toString(), init)

  const response = new NextResponse(res.body, {
    status: res.status,
    statusText: res.statusText,
  })

  // Forward TODAS las cabeceras de respuesta (observabilidad, streaming,
  // cookies, etc.) excepto las que Next.js gestiona o que son hop-by-hop.
  // set-cookie puede aparecer varias veces: usar append para no perder cookies.
  const hopByHop = new Set([
    'connection',
    'keep-alive',
    'proxy-authenticate',
    'proxy-authorization',
    'te',
    'trailers',
    'transfer-encoding',
    'upgrade',
  ])
  res.headers.forEach((value, key) => {
    const lower = key.toLowerCase()
    if (hopByHop.has(lower)) {
      return
    }
    if (lower === 'set-cookie') {
      response.headers.append(key, value)
    } else {
      response.headers.set(key, value)
    }
  })

  return response
}

export const config = {
  matcher: '/api/v1/:path*',
}
