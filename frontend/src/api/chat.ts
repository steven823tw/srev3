import { httpClient } from "./client";
import type { ChatMessage, ChatRequest, ChatResponse } from "@/types/chat";
import type { RiskLevel } from "@/utils/constants";

// v3.3: Default to real backend; set VITE_USE_MOCK=true to use mockData
const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

const mockResponses: Record<string, { content: string; recommendations?: ChatMessage["recommendations"] }> = {
  alerts: {
    content: "I found 7 active alerts. 2 are P0 (Critical) requiring immediate attention:\n\n1. CPU Usage Critical on db-prod-01 (P0) - CPU at 88% for 15+ minutes\n2. Memory Critical on db-prod-01 (P0) - Memory at 90.6%, OOM risk\n\nThe database server appears to be under heavy load. I recommend investigating query load or restarting the PostgreSQL service.",
    recommendations: [
      { id: "r1", title: "Restart PostgreSQL", description: "Restart to clear connection pool", command: "systemctl restart postgresql", risk: "medium" as RiskLevel, category: "remediation" },
      { id: "r2", title: "Check slow queries", description: "Identify expensive queries", command: "SELECT * FROM pg_stat_activity WHERE state = 'active' ORDER BY query_start;", risk: "low" as RiskLevel, category: "investigation" },
    ],
  },
  restart: {
    content: "I can help restart the PostgreSQL service on db-prod-01. This is a medium risk operation that will briefly interrupt database connectivity.\n\nSteps:\n1. Verify active connections are drained\n2. Stop PostgreSQL service\n3. Start PostgreSQL service\n4. Verify health check",
  },
  default: {
    content: "I understand your request. Let me analyze the infrastructure data to provide a recommendation. Based on current metrics, here are the suggested actions:",
    recommendations: [
      { id: "rd1", title: "View dashboard", description: "Check overall system health", command: "/dashboard", risk: "low" as RiskLevel, category: "monitoring" },
    ],
  },
};

export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
  if (USE_MOCK) {
    const msg = request.message.toLowerCase();
    let response = mockResponses["default"]!;
    if (msg.includes("alert") || msg.includes("p0") || msg.includes("critical")) response = mockResponses["alerts"]!;
    if (msg.includes("restart") || msg.includes("postgresql")) response = mockResponses["restart"]!;
    const assistantMsg: ChatMessage = { id: `msg-assistant-${Date.now()}`, role: "assistant", content: response.content, timestamp: new Date().toISOString(), recommendations: response.recommendations };
    return { message: assistantMsg, sessionId: request.sessionId ?? "session-1" };
  }
  return httpClient.post<ChatResponse>("/chat/messages", request);
}
