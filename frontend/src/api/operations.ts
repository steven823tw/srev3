import { httpClient } from "./client";
import type { Operation, OperationListParams, OperationListResponse } from "@/types/operation";
import { adaptOperationList, adaptOperation } from "./adapters";

export async function getOperations(params?: OperationListParams): Promise<OperationListResponse> {
  const raw = await httpClient.get<any>("/operations", params as Record<string, string>);
  return adaptOperationList(raw);
}

export async function getOperationById(id: string): Promise<Operation> {
  const raw = await httpClient.get<any>(`/operations/${id}`);
  return adaptOperation(raw);
}

/** Execute an atomic operation */
export async function executeOperation(
  operationId: string,
  params: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return httpClient.post("/operations/execute", { operation_id: operationId, params });
}

/** Execute batch operations */
export async function executeBatch(
  operations: Array<{ operation_id: string; params: Record<string, unknown> }>,
  stopOnFailure: boolean = true,
): Promise<Record<string, unknown>> {
  return httpClient.post("/operations/batch", { operations, stop_on_failure: stopOnFailure });
}
