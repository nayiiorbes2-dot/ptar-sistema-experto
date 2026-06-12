"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";

type Resumen = {
  id: number;
  fecha_hora: string;
  usuario: string;
  coagulante?: string;
  floculante?: string;
  oxidante?: string;
  nivel_confianza: string;
};

const confianzaColor: Record<string, string> = {
  Alto: "bg-green-100 text-green-800",
  Medio: "bg-yellow-100 text-yellow-800",
  Bajo: "bg-red-100 text-red-800",
  "—": "bg-gray-100 text-gray-600",
};

export default function HistorialPage() {
  const [items, setItems] = useState<Resumen[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listarAnalisis()
      .then(setItems)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Historial de Análisis</h1>

      {error && <div className="bg-red-100 text-red-700 p-2 rounded text-sm mb-3">{error}</div>}
      {loading && <p>Cargando...</p>}

      {!loading && items.length === 0 && (
        <p className="text-gray-500">Aún no hay análisis registrados.</p>
      )}

      {items.length > 0 && (
        <div className="bg-white rounded-xl shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-100 text-left">
              <tr>
                <th className="p-3">ID</th>
                <th className="p-3">Fecha</th>
                <th className="p-3">Usuario</th>
                <th className="p-3">Coagulante</th>
                <th className="p-3">Floculante</th>
                <th className="p-3">Oxidante</th>
                <th className="p-3">Confianza</th>
                <th className="p-3">Reportes</th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id} className="border-t hover:bg-gray-50">
                  <td className="p-3">
                    <Link href={`/historial/${a.id}`} className="text-blue-700 hover:underline">#{a.id}</Link>
                  </td>
                  <td className="p-3">{new Date(a.fecha_hora).toLocaleString()}</td>
                  <td className="p-3">{a.usuario}</td>
                  <td className="p-3">{a.coagulante || "—"}</td>
                  <td className="p-3">{a.floculante || "—"}</td>
                  <td className="p-3">{a.oxidante || "—"}</td>
                  <td className="p-3">
                    <span className={`px-2 py-1 rounded text-xs ${confianzaColor[a.nivel_confianza]}`}>
                      {a.nivel_confianza}
                    </span>
                  </td>
                  <td className="p-3 flex gap-2">
                    <button onClick={() => api.descargarReporte(a.id, "pdf")} className="text-gray-600 hover:underline">PDF</button>
                    <button onClick={() => api.descargarReporte(a.id, "excel")} className="text-green-700 hover:underline">Excel</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
