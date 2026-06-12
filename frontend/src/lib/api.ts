const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ptar_token");
}

export function setToken(token: string) {
  localStorage.setItem("ptar_token", token);
}

export function clearToken() {
  localStorage.removeItem("ptar_token");
}

export function getRol(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("ptar_rol");
}

export function setRol(rol: string) {
  localStorage.setItem("ptar_rol", rol);
}

async function request(path: string, options: RequestInit = {}) {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (!(options.body instanceof URLSearchParams) && options.body) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Error en la solicitud");
  }
  return res;
}

export const api = {
  async login(email: string, password: string) {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    const res = await request("/auth/login", { method: "POST", body: form });
    return res.json();
  },

  async crearAnalisis(data: Record<string, number | string | undefined>) {
    const res = await request("/analisis", { method: "POST", body: JSON.stringify(data) });
    return res.json();
  },

  async listarAnalisis() {
    const res = await request("/analisis");
    return res.json();
  },

  async obtenerAnalisis(id: number) {
    const res = await request(`/analisis/${id}`);
    return res.json();
  },

  async dashboard() {
    const res = await request("/dashboard");
    return res.json();
  },

  reportePdfUrl(id: number) {
    return `${API_URL}/reportes/${id}/pdf`;
  },

  reporteExcelUrl(id: number) {
    return `${API_URL}/reportes/${id}/excel`;
  },

  async descargarReporte(id: number, tipo: "pdf" | "excel") {
    const token = getToken();
    const res = await fetch(`${API_URL}/reportes/${id}/${tipo}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `analisis_${id}.${tipo === "pdf" ? "pdf" : "xlsx"}`;
    a.click();
    window.URL.revokeObjectURL(url);
  },
};
