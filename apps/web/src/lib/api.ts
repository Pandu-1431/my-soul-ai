import createClient, { type Middleware } from "openapi-fetch";

import type { components, paths } from "./api-types";

export type Schemas = components["schemas"];

/** Thrown for non-2xx responses so pages can show the API's message. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

/** FastAPI errors are {detail: string} or {detail: [{msg}]} for validation. */
export function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | undefined)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: unknown; loc?: unknown };
    const field = Array.isArray(first.loc) ? first.loc.at(-1) : undefined;
    const msg = typeof first.msg === "string" ? first.msg : "Invalid input";
    return field && field !== "body" ? `${String(field)}: ${msg}` : msg;
  }
  return `Request failed (${status})`;
}

const onUnauthorized: Middleware = {
  async onResponse({ request, response }) {
    // Any expired or missing session sends the user to the login page.
    const isAuthCall = new URL(request.url).pathname.startsWith("/api/auth/");
    if (response.status === 401 && !isAuthCall && typeof window !== "undefined") {
      const next = encodeURIComponent(window.location.pathname + window.location.search);
      // Outside React (fetch middleware), so the router isn't available; a full load is fine.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign(`/login?next=${next}`);
    }
    return response;
  },
};

/** Same-origin API client: the session cookie is sent automatically. */
export const api = createClient<paths>({
  baseUrl: typeof window === "undefined" ? "http://localhost" : window.location.origin,
  credentials: "same-origin",
});
api.use(onUnauthorized);

/** Unwrap an openapi-fetch result or throw ApiError. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await call;
  if (!response.ok) throw new ApiError(response.status, errorMessage(error, response.status));
  return data as T;
}

/**
 * Untyped JSON call for department workspaces (/api/d/<id>/...), whose routes are
 * added by departments independently. Same session cookie, 401 redirect and
 * error messages as `api`.
 */
export async function apiFetch<T>(
  method: "GET" | "POST" | "PATCH" | "DELETE",
  path: string,
  body?: unknown,
): Promise<T> {
  const response = await fetch(path, {
    method,
    credentials: "same-origin",
    headers: body === undefined ? undefined : { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 401 && typeof window !== "undefined") {
    const next = encodeURIComponent(window.location.pathname + window.location.search);
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign(`/login?next=${next}`);
  }
  const text = await response.text();
  const parsed: unknown = text ? JSON.parse(text) : undefined;
  if (!response.ok) throw new ApiError(response.status, errorMessage(parsed, response.status));
  return parsed as T;
}
