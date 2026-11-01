"use client";

export const dynamic = 'force-dynamic'
import { useEffect, useState } from "react";
import AdminLayout from "@/components/AdminLayout";
import { AdminGuard } from "@/components/AdminGuard";
import { MovieForm } from "@/components/MovieForm";
import { ArrowLeft, Film } from "lucide-react";
import Link from "next/link";

function CreateMovieContent() {
  return (
    <AdminLayout>
      <div className="space-y-6 max-w-3xl mx-auto">
        <div className="flex items-center gap-4">
          <Link
            href="/admin/catalog"
            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-amber-900/20 transition-colors"
            title="Volver"
          >
            <ArrowLeft size={20} />
          </Link>
          <div>
            <span className="page-label">Administración / Catálogo</span>
            <h1 className="page-heading">Nueva Película</h1>
          </div>
        </div>

        <div className="bg-slate-900 border border-white-7 rounded-xl p-6">
          <MovieForm />
        </div>
      </div>
    </AdminLayout>
  );
}

export default function CreateMoviePage() {
  return (
    <AdminGuard>
      <CreateMovieContent />
    </AdminGuard>
  );
}