import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { LoginCanvas } from './LoginCanvas'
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

        {/* Boton OAuth (estilo legacy: dorado, texto negro, mayusculas) */}
        <button
          type="button"
          id="oauth-login-btn"
          className={styles.loginOauthBtn}
          onClick={handleLoginClick}
        >
          Iniciar sesion
        </button>

        <p className={styles.loginInfoText}>
          Accede con tu cuenta OAuth2 segura
        </p>
      </div>
    </div>
  )
}

function handleLoginClick() {
  // El flujo OAuth2 de V2 se gestiona desde el endpoint /users/auth/login-url
  // (el mismo que usa el componente LoginButton). Mantiene coherencia con
  // el backend de V2.
  const btnEl = document.getElementById('oauth-login-btn')
  const btn = btnEl as HTMLButtonElement | null
  if (btn) {
    btn.disabled = true
    btn.textContent = 'Redirigiendo a OAuth2...'
  }

  fetch('/users/auth/login-url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    cache: 'no-store',
  })
    .then(async (res) => {
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.error || 'Error al iniciar el flujo de autenticacion')
      }
      return res.json()
    })
    .then((data) => {
      const { authorization_url } = data as { authorization_url?: string }
      if (!authorization_url) {
        throw new Error('authorization_url no recibida')
      }
      window.location.href = authorization_url
    })
    .catch((err) => {
      console.error('Error iniciando OAuth2:', err)
      if (btn) {
        btn.disabled = false
        btn.textContent = 'Iniciar sesion'
      }
      const errorMsg = document.createElement('p')
      errorMsg.className = styles.loginError
      errorMsg.textContent = 'Error: ' + err.message
      const container = document.getElementById('login-container')
      if (container) {
        const prev = container.querySelector('.' + styles.loginError)
        if (prev) prev.remove()
        container.appendChild(errorMsg)
      }
    })
}
