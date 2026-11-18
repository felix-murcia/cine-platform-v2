"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { performLogout } from "@/lib/logout";

/**
 * Punto de entrada /logout (GET). Revoca la sesion en el backend (borra las
 * cookies httpOnly y el refresh token) antes de volver a /login.
 */
export default function LogoutPage() {
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;

    performLogout().finally(() => {
      if (!cancelled) {
        router.replace("/login");
      }
    });

    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A0A0A]">
      <p className="text-slate-300">Cerrando sesión...</p>
    </div>
  );
}
