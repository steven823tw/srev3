import { httpClient } from "./client";
import type { ScenarioListResponse, ScenarioExecuteResponse, HistoryItem } from "@/types/scenario";

// R4 fix: httpClient already prefixes with http://localhost:8688/api/v1
// (see client.ts BASE_URL), so passing the bare endpoint avoids the
// double-prefix bug "/api/v1/api/v1/scenarios".
export async function getScenarios(params?: { category?: string; level?: string }): Promise<ScenarioListResponse> {
  const sp = new URLSearchParams();
  if (params?.category) sp.set("category", params.category);
  if (params?.level) sp.set("level", params.level);
  const qs = sp.toString();
  return httpClient.get<ScenarioListResponse>(`/scenarios${qs ? `?${qs}` : ""}`);
}

export async function executeScenario(scenarioId: string, params: Record<string, string> = {}): Promise<ScenarioExecuteResponse> {
  return httpClient.post(`/scenarios/execute`, { scenario_id: scenarioId, params: params as any });
}

export async function getScenarioHistory(limit: number = 10): Promise<HistoryItem[]> {
  return httpClient.get(`/scenarios/history?limit=${limit}`);
}
