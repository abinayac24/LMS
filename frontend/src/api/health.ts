// API access lives outside presentation components (spec section 17).
export interface HealthResult {
  status: string;
  requestId: string | null;
}

interface Envelope<T> {
  success: boolean;
  message: string;
  data: T;
  meta: { request_id: string | null };
}

export async function fetchHealth(): Promise<HealthResult> {
  const response = await fetch("/api/v1/health");
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`);
  }
  const body = (await response.json()) as Envelope<{ status: string }>;
  return { status: body.data.status, requestId: body.meta.request_id };
}
