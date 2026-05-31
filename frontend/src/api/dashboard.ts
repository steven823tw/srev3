import { httpClient } from "./client";
import type { DashboardData } from "@/types";

const USE_MOCK = true;

export async function getDashboardData(): Promise<DashboardData> {
  if (USE_MOCK) {
    const { mockDashboardData } = await import("./mockData");
    return { ...mockDashboardData };
  }
  return httpClient.get<DashboardData>("/dashboard");
}
