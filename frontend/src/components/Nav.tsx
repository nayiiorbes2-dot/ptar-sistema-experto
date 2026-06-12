"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { clearToken, getRol, getToken } from "@/lib/api";

export default function Nav() {
  const [logged, setLogged] = useState(false);
  const [rol, setRolState] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    setLogged(!!getToken());
    setRolState(getRol());
  }, []);

  function logout() {
    clearToken();
    router.push("/login");
  }

  if (!logged) return null;

  return (
    <nav className="bg-blue-700 text-white px-4 py-3 flex items-center gap-4">
      <span className="font-bold">Sistema Experto PTAR</span>
      {(rol === "admin" || rol === "operador") && (
        <Link href="/analisis" className="hover:underline">Nuevo Análisis</Link>
      )}
      <Link href="/historial" className="hover:underline">Historial</Link>
      <Link href="/dashboard" className="hover:underline">Dashboard</Link>
      <span className="ml-auto text-sm">Rol: {rol}</span>
      <button onClick={logout} className="bg-blue-900 px-3 py-1 rounded hover:bg-blue-800">
        Salir
      </button>
    </nav>
  );
}
