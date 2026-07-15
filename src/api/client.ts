import { getErrorMessage, isApiErrorPayload } from "./types";
import type { ApiErrorPayload } from "./types";

export class PythonApiError extends Error {
  constructor(public readonly status: number, public readonly payload: ApiErrorPayload, public readonly url: string) {
    super(typeof payload.detail === "string" ? payload.detail : payload.error ?? `Python API request failed (${status})`);
    this.name = "PythonApiError";
  }
}

export interface PythonApiClientOptions { baseUrl?: string; getApiKey?: () => string | undefined; fetchImplementation?: typeof fetch; }

export class PythonApiClient {
  private readonly baseUrl: string;
  private readonly getApiKey: () => string | undefined;
  private readonly fetchImplementation: typeof fetch;
  constructor(options: PythonApiClientOptions = {}) { this.baseUrl = (options.baseUrl ?? import.meta.env.VITE_DATASET_PLATFORM_URL ?? "http://localhost:8000").replace(/\/$/, ""); this.getApiKey = options.getApiKey ?? (() => import.meta.env.VITE_DATASET_PLATFORM_API_KEY); this.fetchImplementation = options.fetchImplementation ?? fetch; }
  async request<T>(path: string, init: RequestInit = {}, requiresApiKey = false): Promise<T> {
    const headers = new Headers(init.headers);
    const apiKey = this.getApiKey();
    if (requiresApiKey && !apiKey) throw new PythonApiError(401, { error: "Python API key is not configured" }, path);
    if (requiresApiKey && apiKey) headers.set("X-API-Key", apiKey);
    if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
    const url = `${this.baseUrl}${path}`;
    const response = await this.fetchImplementation(url, { ...init, headers });
    if (!response.ok) {
      let payload: ApiErrorPayload = {};
      try {
        const parsed = await response.json() as unknown;
        payload = isApiErrorPayload(parsed) ? parsed : { error: getErrorMessage(parsed) };
      } catch {
        payload = { error: response.statusText || "Request failed" };
      }
      throw new PythonApiError(response.status, payload, url);
    }
    if (response.status === 204) return undefined as T;
    const contentType = response.headers.get("content-type") ?? "";
    if (!contentType.includes("application/json")) return undefined as T;
    return await response.json() as T;
  }
  async download(path: string): Promise<Blob> { const response = await this.fetchImplementation(`${this.baseUrl}${path}`); if (!response.ok) throw new PythonApiError(response.status, { error: response.statusText }, path); return response.blob(); }
  form(values: Record<string, unknown>): FormData { const form = new FormData(); Object.entries(values).forEach(([key, value]) => { if (value === undefined || value === null) return; if (value instanceof File) { form.append(key, value); } else if (typeof value === "string") { form.append(key, value); } else if (typeof value === "number" || typeof value === "boolean") { form.append(key, String(value)); } }); return form; }
}

export function jsonBody(value: unknown): string { return JSON.stringify(value); }
