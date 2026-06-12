"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

type Resultado = {
  coagulante?: string;
  floculante?: string;
  oxidante?: string;
  requiere_ajuste_ph: boolean;
  regulador_ph?: string;
  justificacion: string;
  nivel_confianza: string;
  ph_dominante: boolean;
  variables_activadoras: string[];
};

type Clasificacion = {
  variable: string;
  valor: number;
  nivel: string;
  peso: number;
  etiqueta_escala?: string;
};

type AnalisisResp = {
  id: number;
  resultado: Resultado;
  clasificaciones: Clasificacion[];
};

const CAMPOS = [
  { key: "PH", label: "pH", placeholder: "0 - 14", step: "0.1" },
  { key: "TURBIDEZ", label: "Turbidez (NTU)", placeholder: "ej. 600", step: "1" },
  { key: "SST", label: "Sólidos Suspendidos Totales - SST (mg/L)", placeholder: "ej. 120", step: "1" },
  { key: "SDT", label: "Sólidos Disueltos Totales - SDT (mg/L)", placeholder: "ej. 800", step: "1" },
  { key: "HIERRO", label: "Hierro (mg/L)", placeholder: "ej. 0.8", step: "0.01" },
];

const confianzaColor: Record<string, string> = {
  Alto: "bg-green-100 text-green-800 border-green-300",
  Medio: "bg-yellow-100 text-yellow-800 border-yellow-300",
  Bajo: "bg-red-100 text-red-800 border-red-300",
};

export default function AnalisisPage() {
  const router = useRouter();
  const [form, setForm] = useState<Record<string, string>>({
    PH: "", TURBIDEZ: "", SST: "", SDT: "", HIERRO: "", observaciones: "",
  });
  const [resultado, setResultado] = useState<AnalisisResp | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function handleChange(key: string, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setResultado(null);
    setLoading(true);
    try {
      const payload: Record<string, number | string | undefined> = {
        PH: parseFloat(form.PH),
        TURBIDEZ: parseFloat(form.TURBIDEZ),
        SST: parseFloat(form.SST),
        SDT: parseFloat(form.SDT),
        HIERRO: parseFloat(form.HIERRO),
        observaciones: form.observaciones || undefined,
      };
      for (const c of CAMPOS) {
        if (isNaN(payload[c.key] as number)) {
          throw new Error(`El campo ${c.label} es obligatorio y debe ser numérico`);
        }
      }
      const data = await api.crearAnalisis(payload);
      setResultado(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Error al procesar el análisis");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Nuevo Análisis</h1>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow p-6 grid gap-4 sm:grid-cols-2">
        {CAMPOS.map((c) => (
          <div key={c.key}>
            <label className="block text-sm font-medium mb-1">{c.label}</label>
            <input
              type="number" step={c.step} required
              placeholder={c.placeholder}
              value={form[c.key]}
              onChange={(e) => handleChange(c.key, e.target.value)}
              className="w-full border rounded px-3 py-2"
            />
          </div>
        ))}
        <div className="sm:col-span-2">
          <label className="block text-sm font-medium mb-1">Observaciones (opcional)</label>
          <textarea
            value={form.observaciones}
            onChange={(e) => handleChange("observaciones", e.target.value)}
            className="w-full border rounded px-3 py-2" rows={2}
          />
        </div>

        {error && <div className="sm:col-span-2 bg-red-100 text-red-700 p-2 rounded text-sm">{error}</div>}

        <div className="sm:col-span-2">
          <button
            type="submit" disabled={loading}
            className="bg-blue-700 text-white px-6 py-2 rounded font-medium hover:bg-blue-800 disabled:opacity-60"
          >
            {loading ? "Procesando..." : "Generar Recomendación"}
          </button>
        </div>
      </form>

      {resultado && (
        <div className="mt-6 bg-white rounded-xl shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold">Resultado del Análisis #{resultado.id}</h2>
            <span className={`px-3 py-1 rounded-full text-sm border ${confianzaColor[resultado.resultado.nivel_confianza]}`}>
              Confianza: {resultado.resultado.nivel_confianza}
            </span>
          </div>

          <h3 className="font-semibold mb-2">Clasificación de variables</h3>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4">
            {resultado.clasificaciones.map((c) => (
              <div key={c.variable} className="border rounded p-2 text-center">
                <div className="text-xs text-gray-500">{c.variable}</div>
                <div className="font-semibold">{c.valor}</div>
                <div className="text-sm">{c.nivel}</div>
                <div className="text-xs text-gray-400">peso {c.peso}</div>
              </div>
            ))}
          </div>

          <div className="grid sm:grid-cols-2 gap-4 mb-4">
            <ResultItem label="Coagulante recomendado" value={resultado.resultado.coagulante} />
            <ResultItem label="Floculante recomendado" value={resultado.resultado.floculante} />
            <ResultItem label="Oxidante recomendado" value={resultado.resultado.oxidante} />
            <ResultItem
              label="Ajuste de pH"
              value={
                resultado.resultado.requiere_ajuste_ph
                  ? `Sí — ${resultado.resultado.regulador_ph}`
                  : "No requiere"
              }
            />
          </div>

          <div className="mb-4">
            <h3 className="font-semibold mb-1">Justificación técnica</h3>
            <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded border">
              {resultado.resultado.justificacion}
            </p>
          </div>

          <div className="mb-4">
            <h3 className="font-semibold mb-1">Variables que activaron la decisión</h3>
            <div className="flex gap-2 flex-wrap">
              {resultado.resultado.variables_activadoras.map((v) => (
                <span key={v} className="bg-blue-100 text-blue-800 px-2 py-1 rounded text-xs">{v}</span>
              ))}
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => api.descargarReporte(resultado.id, "pdf")}
              className="bg-gray-700 text-white px-4 py-2 rounded text-sm hover:bg-gray-800"
            >
              Descargar PDF
            </button>
            <button
              onClick={() => api.descargarReporte(resultado.id, "excel")}
              className="bg-green-700 text-white px-4 py-2 rounded text-sm hover:bg-green-800"
            >
              Descargar Excel
            </button>
            <button
              onClick={() => router.push("/historial")}
              className="ml-auto text-blue-700 hover:underline text-sm"
            >
              Ver historial →
            </button>
          </div>
        </div>
      )}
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
