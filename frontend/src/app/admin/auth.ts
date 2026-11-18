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

async function validateAdminSession(): Promise<User | null> {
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

export async function requireAdminAuth(): Promise<User> {
  const user = await validateAdminSession()

  if (!user) {
    redirect('/login?redirect=/admin')
  }

  const isAdmin = user.role === 'admin' || user.roles?.includes('ROLE_ADMIN')
  if (!isAdmin) {
    redirect('/?error=forbidden')
  }

  return user
}

export async function getCurrentUser(): Promise<User | null> {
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