"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";

type Clasificacion = { variable: string; valor: number; nivel: string; peso: number; etiqueta_escala?: string };
type ReglaActivada = { tipo: string; codigo: string; descripcion: string; tipo_producto: string; producto?: string; peso: number; es_dominante: boolean };
type Resultado = {
  coagulante?: string; floculante?: string; oxidante?: string;
  requiere_ajuste_ph: boolean; regulador_ph?: string;
  justificacion: string; nivel_confianza: string; ph_dominante: boolean;
  variables_activadoras: string[];
};
type AnalisisDetalle = {
  id: number; fecha_hora: string; usuario: string;
  clasificaciones: Clasificacion[]; reglas_activadas: ReglaActivada[]; resultado: Resultado;
};

export default function DetalleAnalisisPage() {
  const params = useParams();
  const id = Number(params.id);
  const [data, setData] = useState<AnalisisDetalle | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.obtenerAnalisis(id).then(setData).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <div className="bg-red-100 text-red-700 p-2 rounded text-sm">{error}</div>;
  if (!data) return <p>Cargando...</p>;

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <h1 className="text-2xl font-bold mb-1">Análisis #{data.id}</h1>
      <p className="text-sm text-gray-500 mb-4">
        {new Date(data.fecha_hora).toLocaleString()} — Usuario: {data.usuario}
      </p>

      <h3 className="font-semibold mb-2">Clasificación de variables</h3>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4">
        {data.clasificaciones.map((c) => (
          <div key={c.variable} className="border rounded p-2 text-center">
            <div className="text-xs text-gray-500">{c.variable}</div>
            <div className="font-semibold">{c.valor}</div>
            <div className="text-sm">{c.nivel}</div>
            <div className="text-xs text-gray-400">peso {c.peso}</div>
          </div>
        ))}
      </div>

      <h3 className="font-semibold mb-2">Reglas activadas</h3>
      <div className="overflow-x-auto mb-4">
        <table className="w-full text-sm border">
          <thead className="bg-gray-100">
            <tr>
              <th className="p-2 text-left">Tipo</th>
              <th className="p-2 text-left">Código</th>
              <th className="p-2 text-left">Descripción</th>
              <th className="p-2 text-left">Producto</th>
              <th className="p-2 text-left">Peso</th>
              <th className="p-2 text-left">Dominante</th>
            </tr>
          </thead>
          <tbody>
            {data.reglas_activadas.map((r, i) => (
              <tr key={i} className="border-t">
                <td className="p-2">{r.tipo}</td>
                <td className="p-2">{r.codigo}</td>
                <td className="p-2">{r.descripcion}</td>
                <td className="p-2">{r.producto || "—"}</td>
                <td className="p-2">{r.peso}</td>
                <td className="p-2">{r.es_dominante ? "Sí" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="font-semibold mb-2">Resultado</h3>
      <div className="grid sm:grid-cols-2 gap-3 mb-4">
        <ResultItem label="Coagulante" value={data.resultado.coagulante} />
        <ResultItem label="Floculante" value={data.resultado.floculante} />
        <ResultItem label="Oxidante" value={data.resultado.oxidante} />
        <ResultItem
          label="Ajuste de pH"
          value={data.resultado.requiere_ajuste_ph ? `Sí — ${data.resultado.regulador_ph}` : "No requiere"}
        />
        <ResultItem label="Nivel de confianza" value={data.resultado.nivel_confianza} />
        <ResultItem label="pH dominante" value={data.resultado.ph_dominante ? "Sí" : "No"} />
      </div>

      <h3 className="font-semibold mb-1">Justificación técnica</h3>
      <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded border mb-4">{data.resultado.justificacion}</p>

      <div className="flex gap-3">
        <button onClick={() => api.descargarReporte(data.id, "pdf")} className="bg-gray-700 text-white px-4 py-2 rounded text-sm hover:bg-gray-800">
          Descargar PDF
        </button>
        <button onClick={() => api.descargarReporte(data.id, "excel")} className="bg-green-700 text-white px-4 py-2 rounded text-sm hover:bg-green-800">
          Descargar Excel
        </button>
      </div>
    </div>
  );
}

function ResultItem({ label, value }: { label: string; value?: string }) {
  return (
    <div className="border rounded p-3">
      <div className="text-xs text-gray-500">{label}</div>
      <div className="font-semibold text-lg">{value || "—"}</div>
    </div>
  );
}
