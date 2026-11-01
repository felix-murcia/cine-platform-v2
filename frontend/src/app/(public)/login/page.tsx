import { LoginButton } from '@/components/LoginButton'

export default function LoginPage() {
  return (
    <main className="min-h-screen bg-cine-primary text-cine-secondary flex items-center justify-center">
      <div className="px-4">
        <div className="max-w-md mx-auto">
          <h1 className="text-3xl font-bold mb-8 text-center">Cine Platform V2</h1>
          <div className="flex flex-col gap-4">
            <LoginButton />
          </div>
          <p className="mt-8 text-sm text-cine-secondary-70 text-center">
            Al iniciar sesión, aceptas los términos de uso.
          </p>
        </div>
      </div>
    </main>
  )
}
