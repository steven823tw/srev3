/** Ticket types for v3.3. */

export interface Ticket {
  id: string;
  title: string;
  risk_level: "low" | "medium" | "high";
  remediation_type: "auto" | "confirm" | "manual";
  status: string;
  category: string | null;
  target_type: string | null;
  target_id: string | null;
  target_name: string | null;
  platform: string | null;
  description: string | null;
  recommended_action: string | null;
  assigned_to: string | null;
  approved_by: string | null;
  playbook_id: string | null;
  retry_count: number;
  verify_passed: boolean | null;
  created_at: string;
  updated_at: string;
}

export interface TicketListResponse {
  items: Ticket[];
  total: number;
}
