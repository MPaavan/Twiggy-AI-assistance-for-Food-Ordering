const BASE = import.meta.env.VITE_API_URL ?? "";

export type Health = { api: string; database: string };

export async function getHealth(): Promise<Health> {
  const response = await fetch(`${BASE}/api/health`);
  // 503 still carries a health body (database down).
  if (!response.ok && response.status !== 503) throw new Error(`HTTP ${response.status}`);
  return response.json();
}
