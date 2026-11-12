import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { LoginCanvas } from './LoginCanvas'
import { LoginButton } from './LoginButton'
import styles from './login.module.css'

export default async function LoginPage() {
  const cookieStore = await cookies()
  const token = cookieStore.get('cine_access_token')?.value

  if (token) {
    redirect('/')
  }

  return (
    <div className={styles.loginRoot}>
      <LoginCanvas />
      <div className={styles.loginBox} id="login-container">
        {/* Logo */}
        <div className={styles.loginLogo}>
          <svg width="36" height="36" viewBox="0 0 24 24" fill="none">
            <circle cx="12" cy="12" r="10" stroke="#C9A84C" strokeWidth="1.2" />
            <polygon points="10,8 16,12 10,16" fill="#C9A84C" />
          </svg>
        </div>

        {/* Titulo */}
        <h2 className={`${styles.loginTitle} font-playfair`}>
          Cine<span>Platform</span>
        </h2>
        <p className={styles.loginSubtitle}>Streaming Premium</p>
        <div className={styles.loginDivider} />

        {/* Boton OAuth (Client Component: maneja su propio onClick/estado) */}
        <LoginButton />
      </div>
    </div>
  )
}
