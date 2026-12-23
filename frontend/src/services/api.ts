export async function call(path: string, method = "GET", body?: unknown) {
  const token = sessionStorage.getItem("token");
  const response = await fetch(`/api${path}`, {
    method,
    headers: { "Content-Type": "application/json", ...(token && { Authorization: `Bearer ${token}` }) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => null);
  if (response.status === 401 && token) { sessionStorage.clear(); location.reload(); }
  if (!response.ok) throw new Error(
    typeof data?.detail === "string" ? data.detail
    : data?.detail?.[0] ? `${data.detail[0].loc.at(-1)}: ${data.detail[0].msg}`
    : `Server error ${response.status}. Check the backend terminal.`);
  return data;
}