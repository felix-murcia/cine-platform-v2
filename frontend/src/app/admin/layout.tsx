"use client";

import { AuthProvider } from '@/components/AuthProvider';
import AdminLayout from '@/components/AdminLayout';
import { QueryProvider } from '@/components/QueryProvider';

export default function AdminLayoutWrapper({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <QueryProvider>
      <AuthProvider>
        <AdminLayout>{children}</AdminLayout>
      </AuthProvider>
    </QueryProvider>
  );
}