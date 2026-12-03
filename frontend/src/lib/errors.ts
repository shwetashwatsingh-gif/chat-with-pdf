export function getErrorMessage(error: unknown, fallback = "Something went wrong"): string {
  const e = error as { status?: number | string; data?: { detail?: unknown }; error?: string }
  if (!e) return fallback
  const detail = e.data?.detail
  if (typeof detail === "string") return detail
  if (Array.isArray(detail)) {
    return detail
      .map((d: { msg?: string }) => d?.msg)
      .filter(Boolean)
      .join(", ") || fallback
  }
  if (e.status === "FETCH_ERROR") return "Cannot reach the server. Is the backend running?"
  return fallback
}
