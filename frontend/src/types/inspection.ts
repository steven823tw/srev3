/** Inspection types for v3.3. */

export interface CheckUnit {
  id: string;
  name: string;
  category: string;
  platform: string;
  target_type: string;
  collector_type: string;
  analyzer_type: string;
  risk_level: string;
  remediation_type: string | null;
  default_interval_min: number;
  priority: number;
  timeout_sec: number;
  enabled: boolean;
  tags: string[] | null;
  description: string | null;
}

export interface InspectionRun {
  id: string;
  trigger: string;
  platform: string | null;
  status: string;
  total_checks: number;
  passed: number;
  warnings: number;
  criticals: number;
  errors: number;
  tickets_created: number;
  health_score: number | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
}

export interface CheckResult {
  id: string;
  run_id: string;
  check_unit_id: string;
  target_type: string | null;
  target_id: string | null;
  target_name: string | null;
  raw_value: Record<string, unknown> | null;
  parsed_value: number | null;
  status: "pass" | "warning" | "critical" | "error" | "skipped";
  reason: string | null;
  threshold_warn: number | null;
  threshold_crit: number | null;
  skipped: boolean;
  skip_reason: string | null;
  ticket_id: string | null;
  duration_ms: number | null;
  created_at: string;
}

export interface InspectionRunDetail extends InspectionRun {
  results: CheckResult[];
}

export interface HealthScore {
  total_score: number;
  grade: string;
  platforms: Record<string, { score: number; grade: string }>;
  total_checks: number;
  passed: number;
  warnings: number;
  criticals: number;
  errors: number;
  last_run_at: string | null;
}

export interface InspectionRunRequest {
  platform?: string;
  check_unit_ids?: string[];
}
