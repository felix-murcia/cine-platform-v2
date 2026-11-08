'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { performLogout } from '@/lib/logout'

/**
 * Boton de cierre de sesion que revoca la sesion en el backend antes de
 * navegar a /login. Usa POST via apiClient porque /users/auth/logout exige
 * CSRF; un `<form action="/logout">` no existe como ruta (405).
 */
export default function LogoutButton({
  className,
}: {
  className?: string
}) {
  const router = useRouter()
  const [isPending, setIsPending] = useState(false)

  const handleClick = async () => {
    setIsPending(true)
    try {
      await performLogout()
    } finally {
      router.replace('/login')
      setIsPending(false)
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={isPending}
      className={className}
    >
      {isPending ? 'Cerrando sesión...' : 'Cerrar sesión'}
    </button>
  )
}
