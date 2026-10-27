export type { User } from '@/stores/authStore'

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  return <>{children}</>
}
