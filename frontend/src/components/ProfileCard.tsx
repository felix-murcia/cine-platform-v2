import type { User } from '@/types/domain'
import styles from './ProfileCard.module.css'

interface ProfileCardProps {
  user: User
}

export function ProfileCard({ user }: ProfileCardProps) {
  const isAdmin = user.role === 'admin'
  const initial = user.username?.charAt(0).toUpperCase() || '?'

  return (
    <article className={styles.card}>
      <header className={styles.identity}>
        <div className={styles.avatar}>
          {user.avatar_url ? (
            <img src={user.avatar_url} alt="Avatar" />
          ) : (
            <span aria-hidden="true">{initial}</span>
          )}
        </div>

        <div className={styles.identityText}>
          <h2 className={styles.username}>{user.username}</h2>
          <p className={styles.email}>{user.email}</p>
          <div className={styles.badges}>
            <span className={`${styles.badge} ${isAdmin ? styles.badgeAdmin : ''}`}>
              Rol: {user.role}
            </span>
            {isAdmin && (
              <span className={`${styles.badge} ${styles.badgeAdmin}`}>
                Administrador
              </span>
            )}
          </div>
        </div>
      </header>

      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>Información de la cuenta</h3>
        <dl className={styles.infoGrid}>
          <div className={styles.infoItem}>
            <dt className={styles.infoLabel}>ID de usuario</dt>
            <dd className={styles.infoValue}>{user.id}</dd>
          </div>
          <div className={styles.infoItem}>
            <dt className={styles.infoLabel}>Fecha de registro</dt>
            <dd className={styles.infoValue}>
              {user.created_at
                ? new Date(user.created_at).toLocaleDateString('es-ES')
                : '—'}
            </dd>
          </div>
        </dl>
      </section>

      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>Estado de la sesión</h3>
        <dl className={styles.infoGrid}>
          <div className={styles.infoItem}>
            <dt className={styles.infoLabel}>Estado</dt>
            <dd className={`${styles.infoValue} ${styles.status}`}>
              <span className={styles.statusDot} aria-hidden="true" />
              Activa
            </dd>
          </div>
          <div className={styles.infoItem}>
            <dt className={styles.infoLabel}>Último acceso</dt>
            <dd className={styles.infoValue}>
              {user.last_login
                ? new Date(user.last_login).toLocaleString('es-ES')
                : '—'}
            </dd>
          </div>
          <div className={styles.infoItem}>
            <dt className={styles.infoLabel}>Rol de sesión</dt>
            <dd className={styles.infoValue}>{user.role}</dd>
          </div>
        </dl>
      </section>
    </article>
  )
}
