import { useAuthStore } from '@/stores/authStore'

export default function Home() {
  const { isAuthenticated, logout } = useAuthStore.getState()

  return (
    <main className="min-h-screen bg-cine-primary text-cine-secondary">
      <section className="container mx-auto px-4 py-12">
        <h1 className="text-4xl font-bold mb-8">Cine Platform V2</h1>
        {isAuthenticated ? (
          <>
            <p className="mb-6">Bienvenido de vuelta. Elige qué ver:</p>
            <div className="space-y-4">
              <a href="/catalog" className="btn-catalogo bg-cine-accent text-white px-6 py-3 rounded inline-block">
                Ir al Catálogo
              </a>
              <a href="/continue-watching" className="btn-continuar bg-cine-secondary text-cine-primary px-6 py-3 rounded inline-block">
                Continuar viendo
              </a>
            </div>
            <button
              onClick={logout}
              className="btn-salir mt-8 border border-cine-accent text-cine-accent px-6 py-3 rounded inline-block"
            >
              Cerrar sesión
            </button>
          </>
        ) : (
          <>
            <p className="mb-6">Inicia sesión para explorar el catálogo.</p>
            <a
              href="/login"
              className="btn-login bg-cine-accent text-white px-6 py-3 rounded inline-block"
            >
              Iniciar sesión con Google
            </a>
          </>
        )}
      </section>
    </main>
  )
}
