"use client"

import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface OptimizationJob {
  id: string
  movie_id: string
  status: string
  profile: string
  created_at?: string | null
}

export function useOptimizationJobs() {
  return useQuery({
    queryKey: ['optimization-jobs'],
    queryFn: async () => {
      return apiClient.get<OptimizationJob[]>(`/optimizer/jobs`)
    },
  })
}

export function OptimizationJobList() {
  const { data: jobs, isLoading, error } = useOptimizationJobs()

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-cine-secondary-70">Cargando trabajos...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-red-500">Error cargando trabajos</p>
      </div>
    )
  }

  const items = jobs ?? []

  if (items.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <p className="text-cine-secondary-70 mb-4">No hay trabajos de optimización</p>
      </div>
    )
  }

  const statusColors: Record<string, string> = {
    queued: 'bg-cine-secondary-10 text-cine-secondary',
    processing: 'bg-cine-accent-10 text-cine-accent',
    completed: 'bg-green-500/10 text-green-500',
    failed: 'bg-red-500/10 text-red-500',
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold text-cine-secondary mb-8">Cola de Optimización</h1>
      <div className="overflow-x-auto">
        <table className="w-full bg-cine-secondary-5 border border-cine-secondary-20 rounded-lg">
          <thead>
            <tr className="border-b border-cine-secondary-20">
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">
                ID
              </th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">
                Película
              </th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">
                Perfil
              </th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">
                Estado
              </th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-cine-secondary-70 uppercase">
                Fecha
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-cine-secondary-10">
            {items.map((job) => (
              <tr key={job.id} className="hover:bg-cine-secondary-5 transition">
                <td className="px-4 py-3 text-cine-secondary-70 text-sm font-mono">{job.id}</td>
                <td className="px-4 py-3 text-cine-secondary text-sm">{job.movie_id}</td>
                <td className="px-4 py-3 text-cine-secondary text-sm">{job.profile}</td>
                <td className="px-4 py-3 text-sm">
                  <span
                    className={`px-2 py-1 rounded-full text-xs font-medium ${
                      statusColors[job.status] || 'bg-cine-secondary-10 text-cine-secondary'
                    }`}
                  >
                    {job.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-cine-secondary-50 text-xs">
                  {job.created_at ? new Date(job.created_at).toLocaleDateString('es-ES') : '-'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
