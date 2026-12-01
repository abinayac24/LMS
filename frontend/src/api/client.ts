// Low-level API access (spec section 17). Nothing in this file touches the DOM or any storage.

export interface Envelope<T> {
  success: true;
  message: string;
  data: T;
  meta: { request_id: string | null } & Record<string, unknown>;
}

interface ErrorEnvelope {
  success: false;
  message: string;
  error: { code: string; details: Array<Record<string, unknown>> };
  meta: { request_id: string | null };
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Array<Record<string, unknown>>;
  readonly requestId: string | null;

  constructor(
    status: number,
    code: string,
    message: string,
    details: Array<Record<string, unknown>> = [],
    requestId: string | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

// The cookie endpoints (login, refresh, logout) require this header alongside an allow-listed
// Origin (which the browser adds itself): a cross-site page cannot send it (ADR-0025).
export const CSRF_HEADERS = { "X-Requested-With": "agnohire" } as const;

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isErrorEnvelope(value: unknown): value is ErrorEnvelope {
  return (
    isObject(value) &&
    value.success === false &&
    isObject(value.error) &&
    typeof value.error.code === "string"
  );
}

function isEnvelope<T>(value: unknown): value is Envelope<T> {
  return isObject(value) && value.success === true && "data" in value;
}

export function jsonBody(payload: unknown, headers: HeadersInit = {}): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(payload),
  };
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null; // an empty or non-JSON body is handled by the callers' shape checks
  }
}

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Page<T> {
  items: T[];
  meta: PageMeta;
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  return (await requestEnvelope<T>(path, init)).data;
}

// A paginated list: the items plus the pagination meta of the standard envelope.
export async function requestPage<T>(path: string, init: RequestInit = {}): Promise<Page<T>> {
  const body = await requestEnvelope<T[]>(path, init);
  const meta = body.meta as unknown as Partial<PageMeta>;
  if (
    !Array.isArray(body.data) ||
    typeof meta.page !== "number" ||
    typeof meta.page_size !== "number" ||
    typeof meta.total !== "number" ||
    typeof meta.total_pages !== "number"
  ) {
    throw new ApiError(200, "BAD_RESPONSE", "The server sent an unexpected response.");
  }
  return {
    items: body.data,
    meta: {
      page: meta.page,
      page_size: meta.page_size,
      total: meta.total,
      total_pages: meta.total_pages,
    },
  };
}

async function requestEnvelope<T>(path: string, init: RequestInit = {}): Promise<Envelope<T>> {
  let response: Response;
  try {
    response = await fetch(path, { ...init, credentials: "same-origin" });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "The server could not be reached.");
  }
  const body = await readJson(response);
  if (!response.ok) {
    if (isErrorEnvelope(body)) {
      throw new ApiError(
        response.status,
        body.error.code,
        body.message,
        body.error.details,
        body.meta?.request_id ?? null,
      );
    }
    throw new ApiError(
      response.status,
      "HTTP_ERROR",
      `Request failed with status ${response.status}`,
    );
  }
  if (!isEnvelope<T>(body)) {
    throw new ApiError(response.status, "BAD_RESPONSE", "The server sent an unexpected response.");
  }
  return body;
}
