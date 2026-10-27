import Link from 'next/link'

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
}

interface ProfileCardProps {
  user: User
}

export function ProfileCard({ user }: ProfileCardProps) {
  const isAdmin = user.role === 'admin'

  return (
    <div className="max-w-2xl mx-auto bg-cine-secondary/5 border border-cine-secondary/20 rounded-xl p-8">
      <div className="flex items-center gap-6 mb-8">
        <div className="w-24 h-24 rounded-full bg-cine-secondary/20 flex items-center justify-center overflow-hidden">
          {user.avatar_url ? (
            <img src={user.avatar_url} alt="Avatar" className="w-full h-full object-cover" />
          ) : (
            <span className="text-2xl font-bold text-cine-secondary">
              {user.username.charAt(0).toUpperCase()}
            </span>
          )}
        </div>
        <div>
          <h2 className="text-2xl font-bold text-cine-secondary">{user.username}</h2>
          <p className="text-cine-secondary/70">{user.email}</p>
          <div className="flex items-center gap-2 mt-2">
            <span
              className={`text-xs font-medium px-2 py-1 rounded ${
                isAdmin
                  ? 'bg-cine-accent text-white'
                  : 'bg-cine-secondary/10 text-cine-secondary/70'
              }`}
            >
              Rol: {user.role}
            </span>
            {isAdmin && (
              <span className="text-xs bg-cine-accent/10 text-cine-accent px-2 py-1 rounded">
                Administrador
              </span>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-cine-secondary/5 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-cine-secondary/70 mb-3 uppercase tracking-wider">
            ID de usuario
          </h3>
          <p className="text-cine-secondary">{user.id}</p>
        </div>
        <div className="bg-cine-secondary/5 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-cine-secondary/70 mb-3 uppercase tracking-wider">
            Fecha de registro
          </h3>
          <p className="text-cine-secondary">{new Date().toLocaleDateString('es-ES')}</p>
        </div>
      </div>

      <div className="mt-8">
        <Link
          href="/"
          className="bg-cine-accent text-white px-6 py-3 rounded-lg font-medium hover:opacity-90 transition inline-block"
        >
          Volver al inicio
        </Link>
      </div>
    </div>
  )
}
