import { NextResponse, type NextRequest } from 'next/server'

/**
 * Proxy de desarrollo: reenvia las peticiones a /api/v1 al backend
 * (:5000) reenviando las cookies de sesion del navegador.
 *
 * Por qué es necesario:
 *  - frontend (:3001) y backend (:5000) son puertos distintos =>
 *    fetch cross-origin del navegador.
 *  - SameSite=Lax NO envia cookies en fetch cross-origin, por lo que
 *    la hidratacion de sesion (GET /users/auth/me) fallaba en el
 *    navegador aunque page.request (Node) funcionara.
 *  - Con este middleware, el navegador llama a /api/v1 (mismo origen,
 *    las cookies viajan), el middleware reenvia al backend con las
 *    cookies, y devuelve la respuesta (incluyendo set-cookie).
 *
 * Solo para desarrollo/E2E. En produccion, frontend y API deben
 * compartir dominio registrable (ADR-015) o usarse SameSite=None;
 * Secure con HTTPS.
 */
export async function middleware(request: NextRequest) {
  if (request.nextUrl.pathname.startsWith('/api/v1')) {
    const backendUrl = new URL(request.nextUrl.pathname, 'http://localhost:5000')
    backendUrl.search = request.nextUrl.search

    const init: RequestInit = {
      method: request.method,
      headers: new Headers(request.headers),
    }
    // Next.js ya incluye cookie en request.headers; no lo tocamos.
    // Para peticiones con cuerpo, Next.js lo expone via request.body.
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      init.body = await request.arrayBuffer()
    }

    const res = await fetch(backendUrl.toString(), init)

    const response = new NextResponse(res.body, {
      status: res.status,
      statusText: res.statusText,
    })

    // Copiar cabeceras de respuesta (excepto las que Next.js gestiona)
    const contentType = res.headers.get('content-type')
    if (contentType) {
      response.headers.set('content-type', contentType)
    }

    // Reenviar set-cookie del backend al navegador (sesion, refresh, csrf)
    for (const cookie of res.headers.getSetCookie()) {
      response.headers.append('set-cookie', cookie)
    }

    return response
  }

  return NextResponse.next()
}

export const config = {
  matcher: '/api/v1/:path*',
}
