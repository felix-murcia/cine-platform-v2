import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { apiClient } from '@/lib/api'

interface User {
  id: string
  email: string
  username: string
  role: string
  roles?: string[]
  is_active: boolean
}

async function validateUserSession(): Promise<User | null> {
  const cookieStore = await cookies()
  const sessionToken = cookieStore.get('cine_access_token')?.value

  if (!sessionToken) {
    return null
  }

  try {
    const user = await apiClient.get<User>('/users/auth/me', {
      headers: {
        Cookie: `cine_access_token=${sessionToken}`,
      },
    })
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