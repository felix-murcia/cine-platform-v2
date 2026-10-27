import { MovieList } from '@/components/MovieList'

export default function CatalogPage() {
  return (
    <main className="min-h-screen bg-cine-primary text-cine-secondary">
      <section className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">Catálogo de Películas</h1>
        <MovieList limit={24} />
      </section>
    </main>
  )
}
