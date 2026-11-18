import { requireAuth } from '../auth'
import SettingsPageClient from './SettingsPageClient'

export default async function SettingsPage() {
  const user = await requireAuth()

  return <SettingsPageClient user={user} />
}