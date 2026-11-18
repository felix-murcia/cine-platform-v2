import { requireAdminAuth } from './auth'
import { QueryProvider } from '@/components/QueryProvider'
import { AuthProvider } from '@/components/AuthProvider'
import { AdminGuard } from '@/components/AdminGuard'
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
        <AdminGuard>
          <div className="bg-a-bg text-a-text-1 min-h-screen">
            <PublicLayout>{children}</PublicLayout>
          </div>
        </AdminGuard>
      </AuthProvider>
    </QueryProvider>
  )
}