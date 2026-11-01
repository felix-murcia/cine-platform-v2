"use client";

import { AuthProvider } from '@/components/AuthProvider';
import PublicLayout from '@/components/PublicLayout';
import { QueryProvider } from '@/components/QueryProvider';

export default function PublicLayoutWrapper({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <QueryProvider>
      <AuthProvider>
        <PublicLayout>{children}</PublicLayout>
      </AuthProvider>
    </QueryProvider>
  );
}