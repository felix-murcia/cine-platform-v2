import { NextResponse, type NextRequest } from 'next/server'

/**
 * Middleware global de Cine Platform V2.
 *
 * Paradigma: aplicacion privada (familiar). Ninguna ruta es accesible sin
 * sesion valida (cookie `cine_access_token`). Solo `/login` y `/auth/callback`
 * son publicas, junto con los assets estaticos y el proxy de API.
 *
 * Flujo:
 *  1. Assets estaticos (_next/*, favicon): siempre dejan pasar.
 *  2. /api/v1/*: proxy al backend (sin tocar, misma logica que antes).
 *  3. /login y /auth/callback: rutas publicas. Si ya hay sesion, redirigen a /.
 *  4. Cualquier otra ruta: requiere cookie cine_access_token. Si falta, 307 a /login.
 */
export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl

  // 1. Assets estaticos: nunca requieren autenticacion.
  if (
    pathname.startsWith('/_next/static') ||
    pathname.startsWith('/_next/image') ||
    pathname === '/favicon.ico' ||
    pathname === '/favicon.svg'
  ) {
    return NextResponse.next()
  }

  // 2. Rutas de API: proxy al backend (mismo comportamiento que antes).
  if (pathname.startsWith('/api/v1')) {
    return proxyToBackend(request)
  }

  // 3. Rutas publicas de autenticacion (no requieren sesion previa).
  if (pathname === '/login' || pathname === '/auth/callback') {
    const token = request.cookies.get('cine_access_token')?.value
    if (token) {
      // Ya hay sesion: ir al home (catalogo).
      return NextResponse.redirect(new URL('/', request.url))
    }
    return NextResponse.next()
  }

  // 4. Cualquier otra ruta: requiere cookie de sesion.
  const token = request.cookies.get('cine_access_token')?.value
  if (!token) {
    return NextResponse.redirect(new URL('/login', request.url))
  }

  return NextResponse.next()
}

/**
 * Reenvia peticiones a /api/v1 al backend, preservando cookies, cabeceras
 * de request y response (incluido Set-Cookie multiple via append).
 */
async function proxyToBackend(request: NextRequest): Promise<NextResponse> {
  // En desarrollo local (fuera de Docker), el backend está en host:5003
  // En Docker, usa BACKEND_URL=http://backend:5000
  const backendBase = process.env.BACKEND_URL || 'http://100.91.167.17:5003'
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

  // La redireccion del callback OAuth la debe seguir el navegador, no el proxy.
  if (request.nextUrl.pathname === '/api/v1/users/auth/callback') {
    init.redirect = 'manual'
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
  matcher: ['/((?!_next/static|_next/image|favicon.ico|favicon.svg).*)'],
}
