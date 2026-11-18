import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import LoginClient from './LoginClient'
import './login-global.css'

export default async function LoginPage() {
  const cookieStore = await cookies()
  const token = cookieStore.get('cine_access_token')?.value

  if (token) {
    redirect('/')
  }

  return <LoginClient />
}
