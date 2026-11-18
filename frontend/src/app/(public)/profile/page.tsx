import { requireAuth } from '../auth'
import { ProfileCard } from '@/components/ProfileCard'
import LogoutButton from '@/components/LogoutButton'
import styles from './page.module.css'
import Link from 'next/link'

export default async function ProfilePage() {
  const user = await requireAuth()

  return (
    <div className={styles.page}>
      <header className="page-topbar">
        <div className="page-topbar-left">
          <span className="page-label">Cuenta</span>
          <h1 className="page-heading">Mi Perfil</h1>
        </div>
        <div className="page-topbar-right">
          <Link href="/" className={styles.secondaryButton}>
            Volver al inicio
          </Link>
        </div>
      </header>

      <ProfileCard user={user} />

      <div className={styles.actions}>
        <LogoutButton className={styles.dangerButton} />
      </div>
    </div>
  )
}