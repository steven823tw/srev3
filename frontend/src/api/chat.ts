import { httpClient } from "./client";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  recommendations?: Array<{
    id: string;
    title: string;
    description: string;
    command: string;
    risk: string;
    category: string;
  }>;
}

export interface ChatRequest {
  message: string;
  sessionId?: string;
}

export interface ChatResponse {
  message: ChatMessage;
  sessionId: string;
}

export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
  return httpClient.post<ChatResponse>("/chat/messages", request);
}
