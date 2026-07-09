export interface StepParam {
  [key: string]: string | number | boolean;
}

export interface StepDefinition {
  step_type: string;
  action: string | null;
  description: string;
  params?: Record<string, string | number | boolean>;
}

export interface Scenario {
  id: string;
  name: string;
  category: string;
  level: string;
  priority: string;
  frequency: string;
  target_mttr: string;
  step_count: number;
  description: string;
  steps: StepDefinition[];
}

export interface ScenarioListResponse {
  items: Scenario[];
  total: number;
  categories: string[];
}

export interface ScenarioStepResult {
  step_number: number;
  step_type: string;
  action: string | null;
  description: string;
  status: string;
  output: Record<string, unknown>;
  error: string | null;
  duration_ms: number;
}

export interface ScenarioExecuteResponse {
  scenario_id: string;
  status: string;
  started_at: string;
  completed_at: string | null;
  steps: ScenarioStepResult[];
  error: string | null;
}

export interface HistoryItem extends ScenarioExecuteResponse {}
