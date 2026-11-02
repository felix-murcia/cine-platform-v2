import { redirect } from 'next/navigation'

interface AuthCallbackPageProps {
  searchParams: Promise<{ code?: string; state?: string; error?: string }>
}

export default async function AuthCallbackPage({ searchParams }: AuthCallbackPageProps) {
  const params = await searchParams
  const error = params.error

  if (error) {
    redirect(`/login?error=${encodeURIComponent(error)}`)
  } else {
    // Callback BFF: el backend ya ha procesado el código y fijado cookies.
    // Redirigir a home para que el layout recupere la sesión via /auth/me.
    redirect('/')
  }
}
