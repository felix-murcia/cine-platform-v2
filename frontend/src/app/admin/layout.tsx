import { requireAdminAuth } from './auth'
import { QueryProvider } from '@/components/QueryProvider'
import PublicLayout from '@/components/PublicLayout'

export default async function AdminLayoutWrapper({
  children,
}: {
  children: React.ReactNode
}) {
  await requireAdminAuth()

  return (
    <QueryProvider>
      <PublicLayout>{children}</PublicLayout>
    </QueryProvider>
  )
}