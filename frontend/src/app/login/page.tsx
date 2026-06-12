"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, setToken, setRol } from "@/lib/api";

function decodeRol(token: string): string {
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    return payload.rol || "";
  } catch {
    return "";
  }
}

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await api.login(email, password);
      setToken(data.access_token);
      setRol(decodeRol(data.access_token));
      router.push("/historial");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error al iniciar sesión");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex items-center justify-center min-h-[80vh]">
      <form onSubmit={handleSubmit} className="bg-white p-8 rounded-xl shadow-md w-full max-w-sm">
        <h1 className="text-xl font-bold mb-4 text-center">Sistema Experto PTAR</h1>
        <p className="text-sm text-gray-500 mb-6 text-center">Inicia sesión para continuar</p>

        {error && <div className="bg-red-100 text-red-700 p-2 rounded mb-3 text-sm">{error}</div>}

        <label className="block text-sm font-medium mb-1">Email</label>
        <input
          type="email" required value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full border rounded px-3 py-2 mb-3"
          placeholder="admin@ptar.local"
        />

        <label className="block text-sm font-medium mb-1">Contraseña</label>
        <input
          type="password" required value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full border rounded px-3 py-2 mb-5"
        />

        <button
          type="submit" disabled={loading}
          className="w-full bg-blue-700 text-white rounded py-2 font-medium hover:bg-blue-800 disabled:opacity-60"
        >
          {loading ? "Ingresando..." : "Ingresar"}
        </button>
      </form>
    </div>
  );
}
