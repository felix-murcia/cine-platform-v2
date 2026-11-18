"use client"

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'

interface User {
  id: string
  email: string
  username: string
  role: string
  is_active: boolean
  oauth_provider?: string | null
  oauth_id?: string | null
  avatar_url?: string | null
  created_at?: string | null
  last_login?: string | null
}

interface UserPage {
  items: User[]
  total: number
  limit: number
  offset: number
}

export function useUsers(limit: number, offset: number) {
  return useQuery({
    queryKey: ['users', limit, offset],
    queryFn: async () => {
      return apiClient.get<UserPage>(`/users?limit=${limit}&offset=${offset}`)
    },
    enabled: limit > 0,
  })
}

export function useUser(userId: string) {
  return useQuery({
    queryKey: ['user', userId],
    queryFn: async () => {
      return apiClient.get<User>(`/users/${userId}`)
    },
    enabled: !!userId,
  })
}

export function useCreateUser() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { email: string; username: string; role?: string; is_active?: boolean }) => {
      return apiClient.post<User>(`/users`, payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })
}

export function useUpdateUser() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ userId, data }: { userId: string; data: Partial<User> }) => {
      return apiClient.put<User>(`/users/${userId}`, data)
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      queryClient.invalidateQueries({ queryKey: ['user', data.id] })
    },
  })
}
