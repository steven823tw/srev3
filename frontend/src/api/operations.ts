import { httpClient } from "./client";
import type { Operation, OperationListParams, OperationListResponse } from "@/types/operation";

const USE_MOCK = true;

export async function getOperations(params?: OperationListParams): Promise<OperationListResponse> {
  if (USE_MOCK) {
    const { mockOperations } = await import("./mockData");
    let filtered = [...mockOperations];
    if (params?.status) filtered = filtered.filter(o => o.status === params.status);
    return { items: filtered, total: filtered.length };
  }
  return httpClient.get<OperationListResponse>("/operations", params as Record<string, string>);
}

export async function getOperationById(id: string): Promise<Operation> {
  if (USE_MOCK) {
    const { mockOperations } = await import("./mockData");
    const op = mockOperations.find(o => o.id === id);
    if (!op) throw new Error("Operation not found");
    return op;
  }
  return httpClient.get<Operation>(`/operations/${id}`);
}
