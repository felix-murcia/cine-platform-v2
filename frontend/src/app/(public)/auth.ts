import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:5000'

interface User {
  id: string
  email: string
  username: string
  role: string
  roles?: string[]
  is_active: boolean
}

async function fetchFromBackend<T>(path: string, sessionToken: string): Promise<T> {
  const res = await fetch(`${BACKEND_URL}${path}`, {
    headers: {
      Cookie: `cine_access_token=${sessionToken}`,
      'Content-Type': 'application/json',
    },
    cache: 'no-store',
  })

  if (!res.ok) {
    throw new Error(`Backend error ${res.status}`)
  }
  return res.json()
}

async function validateUserSession(): Promise<User | null> {
  const cookieStore = await cookies()
  const sessionToken = cookieStore.get('cine_access_token')?.value

  if (!sessionToken) {
    return null
  }

  try {
    const user = await fetchFromBackend<User>('/api/v1/users/auth/me', sessionToken)
    return user
  } catch {
    return null
  }
}

export async function requireAuth(currentPath?: string): Promise<User> {
  const user = await validateUserSession()

  if (!user) {
    const redirectPath = currentPath ? encodeURIComponent(currentPath) : '/profile'
    redirect('/login?redirect=' + redirectPath)
  }

  return user
}

export async function getCurrentUser(): Promise<User | null> {
  return validateUserSession()
}