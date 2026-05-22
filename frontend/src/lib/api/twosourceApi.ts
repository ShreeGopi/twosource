import type { Analysis, AnalysisCreateRequest, AnalysisReport, MarketFitDiagnosis, RealityProfile, SourcePayload } from "@/lib/types/twosource";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    }
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || `Request failed with ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export const twosourceApi = {
  health: () => request<{ status: string; service: string }>("/health"),
  createAnalysis: (payload: AnalysisCreateRequest) =>
    request<Analysis>("/analyses/create", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  saveSources: (analysisId: string, payload: SourcePayload) =>
    request<{ sources: number }>(`/analyses/${analysisId}/sources`, {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  verify: (analysisId: string) =>
    request<{ proof_checks: number }>(`/analyses/${analysisId}/verify`, {
      method: "POST"
    }),
  report: (analysisId: string) => request<AnalysisReport>(`/analyses/${analysisId}/report`),
  runReality: (analysisId: string) =>
    request<RealityProfile>(`/analyses/${analysisId}/reality`, {
      method: "POST"
    }),
  reality: (analysisId: string) => request<RealityProfile>(`/analyses/${analysisId}/reality`),
  runDiagnosis: (analysisId: string) =>
    request<MarketFitDiagnosis>(`/analyses/${analysisId}/diagnosis`, {
      method: "POST"
    }),
  diagnosis: (analysisId: string) => request<MarketFitDiagnosis>(`/analyses/${analysisId}/diagnosis`)
};
