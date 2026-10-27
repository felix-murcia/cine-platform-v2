"use client"

import { OptimizationJobList } from '@/components/OptimizationJobList'

export default function OptimizePage() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-3xl font-bold text-cine-secondary">Optimizador de Video</h1>
      </div>
      <OptimizationJobList />
    </div>
  )
}
