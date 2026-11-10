import { requireAdminAuth } from './auth'
import { QueryProvider } from '@/components/QueryProvider'
import { AuthProvider } from '@/components/AuthProvider'
import PublicLayout from '@/components/PublicLayout'

export default async function AdminLayoutWrapper({
  children,
}: {
  children: React.ReactNode
}) {
  await requireAdminAuth()

  return (
    <QueryProvider>
      <AuthProvider>
        <PublicLayout>{children}</PublicLayout>
      </AuthProvider>
    </QueryProvider>
  )
}