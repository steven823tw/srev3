import { httpClient } from "./client";
import type { Ticket, TicketListResponse } from "@/types/ticket";
import { adaptTicketList, adaptTicket } from "./adapters";

export async function getTickets(params?: Record<string, string | number | boolean | undefined>): Promise<TicketListResponse> {
  const raw = await httpClient.get<any>("/tickets", params);
  return adaptTicketList(raw);
}

export async function getTicket(ticketId: string): Promise<Ticket> {
  const raw = await httpClient.get<any>(`/tickets/${ticketId}`);
  return adaptTicket(raw);
}

export async function createTicket(data: {
  title: string;
  description?: string;
  risk_level?: string;
  platform?: string;
}): Promise<Ticket> {
  const raw = await httpClient.post<any>("/tickets", data);
  return adaptTicket(raw);
}

export async function approveTicket(ticketId: string): Promise<Ticket> {
  const raw = await httpClient.post<any>(`/tickets/${ticketId}/approve`);
  return adaptTicket(raw);
}

export async function rejectTicket(ticketId: string): Promise<Ticket> {
  const raw = await httpClient.post<any>(`/tickets/${ticketId}/reject`);
  return adaptTicket(raw);
}

export async function closeTicket(ticketId: string, verifyPassed = true): Promise<Ticket> {
  const raw = await httpClient.post<any>(`/tickets/${ticketId}/close?verify_passed=${verifyPassed}`);
  return adaptTicket(raw);
}
