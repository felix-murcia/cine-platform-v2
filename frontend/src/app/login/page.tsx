import LoginClient from './LoginClient'
import './login-global.css'

const LOGIN_ERRORS: Record<string, string> = {
  inactive: 'Tu cuenta está desactivada. Contacta con el administrador.',
}
const GENERIC_LOGIN_ERROR = 'No se ha podido iniciar sesión. Inténtalo de nuevo.'

export default function LoginPage({ searchParams }: { searchParams: { error?: string } }) {
  const { error } = searchParams
  // El parámetro nunca se muestra: solo elige un mensaje propio.
  const message = error ? (LOGIN_ERRORS[error] ?? GENERIC_LOGIN_ERROR) : null
  return <LoginClient initialError={message} />
}
