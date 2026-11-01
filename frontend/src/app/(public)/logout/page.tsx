"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/authStore";

export default function LogoutPage() {
  const router = useRouter();
  const { logout } = useAuthStore();

  useEffect(() => {
    // Clear any OAuth PKCE state
    if (typeof window !== "undefined") {
      sessionStorage.removeItem("cine_oauth_state");
      sessionStorage.removeItem("cine_pkce_verifier");
      localStorage.removeItem("cine_oauth_state");
      localStorage.removeItem("cine_pkce_verifier");
    }

    // Clear auth store
    logout();

    // Redirect to login or external OAuth logout
    // The OAuth2 proxy handles the actual logout
    router.replace("/login");
  }, [logout, router]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0A0A0A]">
      <p className="text-slate-300">Cerrando sesión...</p>
    </div>
  );
}