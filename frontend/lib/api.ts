import type {
  AppMetadata,
  DualHorizonCompareResponse,
  HealthResponse,
  IntegratedMetadata,
  PricePredictResponse,
  WeatherPredictResponse,
  YieldPredictResponse,
} from "@/types/api";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        message = errBody.detail
          .map((d: { msg?: string }) => d.msg || JSON.stringify(d))
          .join("; ");
      }
    } catch {
      // Ignore non-JSON error body
    }
    throw new Error(message);
  }

  return (await res.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health");
}

export function fetchMetadata(): Promise<AppMetadata> {
  return requestJson<AppMetadata>("/api/metadata");
}

export function predictWeather(payload: {
  target_year: number;
  target_month: number;
}): Promise<WeatherPredictResponse> {
  return requestJson<WeatherPredictResponse>("/api/weather/predict", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function predictYield(payload: {
  district: string;
  crop: string;
  season: string;
  target_year: number;
}): Promise<YieldPredictResponse> {
  return requestJson<YieldPredictResponse>("/api/yield/predict", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function predictPrice(payload: {
  apmc: string;
  commodity: string;
  target_year: number;
  target_month: number;
}): Promise<PricePredictResponse> {
  return requestJson<PricePredictResponse>("/api/price/predict", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchIntegratedMetadata(): Promise<IntegratedMetadata> {
  return requestJson<IntegratedMetadata>("/api/integrated/metadata");
}

export function fetchIntegratedCompare(payload: {
  commodity: string;
  apmc: string;
  season: string;
  cycle_year: number;
  arrivals_scenario: string;
}): Promise<DualHorizonCompareResponse> {
  return requestJson<DualHorizonCompareResponse>("/api/integrated/compare", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
