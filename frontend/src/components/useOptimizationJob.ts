"use client"

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface OptimizationJob {
  id: string
  movie_id: string
  status: string
  profile: string
  result_file_path?: string | null
  error_message?: string | null
  created_at?: string | null
  started_at?: string | null
  completed_at?: string | null
}

export function useCreateOptimizationJob() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { movie_id: string; profile: string; status?: string }) => {
      return apiClient.post<OptimizationJob>(`/optimizer/jobs`, payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimization-jobs'] })
    },
  })
}

export function useOptimizationJob(jobId: string) {
  return useQuery({
    queryKey: ['optimization-job', jobId],
    queryFn: async () => {
      return apiClient.get<OptimizationJob>(`/optimizer/jobs/${jobId}`)
    },
    enabled: !!jobId,
  })
}

export function useUpdateOptimizationJobStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ jobId, status }: { jobId: string; status: string }) => {
      return apiClient.put<OptimizationJob>(
        `/optimizer/jobs/${jobId}/status?status=${encodeURIComponent(status)}`
      )
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['optimization-jobs'] })
      queryClient.invalidateQueries({ queryKey: ['optimization-job', data.id] })
    },
  })
}
