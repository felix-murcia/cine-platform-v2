import Link from 'next/link'

interface User {
  id: string
  email: string
  username: string
  role: string
  avatar_url?: string | null
  last_login?: string | null
  created_at?: string | null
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
          <p className="text-cine-secondary">{user.created_at ? new Date(user.created_at).toLocaleDateString('es-ES') : '—'}</p>
        </div>
      </div>

      <div className="bg-cine-secondary/5 rounded-lg p-4 mt-4 md:mt-0 md:col-span-2">
        <h3 className="text-sm font-semibold text-cine-secondary/70 mb-3 uppercase tracking-wider">
          Sesión actual
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-cine-secondary/70 text-xs uppercase tracking-wider mb-1">Estado</p>
            <p className="text-cine-secondary flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-cine-accent"></span>
              Activa
            </p>
          </div>
          <div>
            <p className="text-cine-secondary/70 text-xs uppercase tracking-wider mb-1">Último acceso</p>
            <p className="text-cine-secondary">
              {user.last_login ? new Date(user.last_login).toLocaleString('es-ES') : '—'}
            </p>
          </div>
          <div>
            <p className="text-cine-secondary/70 text-xs uppercase tracking-wider mb-1">Rol de sesión</p>
            <p className="text-cine-secondary">{user.role}</p>
          </div>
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
