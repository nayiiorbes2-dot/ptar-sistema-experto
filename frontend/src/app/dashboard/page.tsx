"use client";
import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { api } from "@/lib/api";

type DashboardData = {
  total_analisis: number;
  tratamientos_mas_recomendados: Record<string, Record<string, number>>;
  variables_promedio: Record<string, number>;
  confianza_distribucion: Record<string, number>;
};

const TIPOS_LABEL: Record<string, string> = {
  coagulante: "Coagulantes",
  floculante: "Floculantes",
  oxidante: "Oxidantes",
  regulador_ph: "Reguladores de pH",
};

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboard().then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="bg-red-100 text-red-700 p-2 rounded text-sm">{error}</div>;
  if (!data) return <p>Cargando...</p>;

  return (
    <div className="grid gap-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <div className="bg-white rounded-xl shadow p-6">
        <div className="text-sm text-gray-500">Total de análisis realizados</div>
        <div className="text-4xl font-bold text-blue-700">{data.total_analisis}</div>
      </div>

      <div className="bg-white rounded-xl shadow p-6">
        <h2 className="font-semibold mb-3">Promedio de variables ingresadas</h2>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={Object.entries(data.variables_promedio).map(([k, v]) => ({ variable: k, promedio: Number(v.toFixed(2)) }))}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="variable" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="promedio" fill="#2563eb" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-white rounded-xl shadow p-6">
        <h2 className="font-semibold mb-3">Distribución de nivel de confianza</h2>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={Object.entries(data.confianza_distribucion).map(([k, v]) => ({ nivel: k, cantidad: v }))}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="nivel" />
            <YAxis allowDecimals={false} />
            <Tooltip />
            <Bar dataKey="cantidad" fill="#16a34a" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="grid sm:grid-cols-2 gap-6">
        {Object.entries(data.tratamientos_mas_recomendados).map(([tipo, conteos]) => (
          <div key={tipo} className="bg-white rounded-xl shadow p-6">
            <h2 className="font-semibold mb-3">{TIPOS_LABEL[tipo] || tipo}</h2>
            {Object.keys(conteos).length === 0 && <p className="text-gray-500 text-sm">Sin datos aún</p>}
            <ul className="text-sm">
              {Object.entries(conteos)
                .sort((a, b) => b[1] - a[1])
                .map(([prod, cnt]) => (
                  <li key={prod} className="flex justify-between border-b py-1">
                    <span>{prod}</span>
                    <span className="font-semibold">{cnt}</span>
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
