"use client";

import { QueryClientProvider } from '@tanstack/react-query';
import { queryClient } from '@/lib/queryClient';
import { AuthProvider } from '@/components/AuthProvider';
import { PublicLayout } from '@/components/PublicLayout';

export default function PublicLayoutWrapper({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <PublicLayout>{children}</PublicLayout>
      </AuthProvider>
    </QueryClientProvider>
  );
}