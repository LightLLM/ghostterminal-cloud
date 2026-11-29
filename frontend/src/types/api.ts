export interface HealthResponse {
  status: string
  version: string
  fixture_version: string
  active_mutations: string[]
}

export interface LegacyCommandResponse {
  command: string
  output: string
  tx_count: number
}

export interface InventoryItem {
  item_id: string
  description: string
  unit: string
  location: string
  quantity: number
  reorder_point: number
  max_quantity: number
}

export interface Transaction {
  tx_id: string
  timestamp: string
  operation: string
  item_id: string
  quantity: number
  location_from: string | null
  location_to: string | null
  operator: string
  status: string
  reject_reason: string | null
}

export interface OperationResult {
  success: boolean
  tx_id?: string
  message: string
  item_id?: string
  quantity_before?: number
  quantity_after?: number
  reject_reason?: string
}

export interface BusinessRule {
  rule_id: string
  title: string
  requirement: string
  source_file: string
  source_function: string
  source_lines: string
  preconditions: string[]
  expected_result: string
  failure_behaviour: string
  state_changes: string[]
  acceptance_criteria: string
  associated_tests: string[]
  associated_spec: string
  review_status: string
}

export interface MutationSpec {
  id: string
  name: string
  description: string
  affected_rule: string
  affected_method: string
  expected_behaviour: string
  mutated_behaviour: string
  business_consequence: string
  detected_by_scenarios: string[]
  active: boolean
}

export interface ScenarioOperation {
  command: string
  outcome_match: boolean
  legacy_accepted: boolean
  modern_accepted: boolean
  legacy_qty: number | null
  modern_qty: number | null
  diverged: boolean
  divergence_reason: string | null
}

export interface ScenarioResult {
  id: string
  description: string
  diverged: boolean
  first_divergence_idx: number | null
  fingerprints_match: boolean
  invariant_violations: string[]
  operations: ScenarioOperation[]
}

export interface Counterexample {
  scenario_id: string
  first_divergent_op: string
  legacy_result: string
  modern_result: string
  field_differences: { field: string; legacy_value: unknown; modern_value: unknown; difference: number }[]
  violated_rule: string
  reproduction: string[]
  business_impact: string
  explanation: string
}

export interface VerificationReport {
  report_id: string
  timestamp: string
  total_scenarios: number
  matched_scenarios: number
  diverged_scenarios: number
  active_mutations: string[]
  legacy_fingerprint: string
  modern_fingerprint: string
  fingerprints_match: boolean
  sha256: string
  scenarios: ScenarioResult[]
  counterexamples: Counterexample[]
}

export interface ReconciliationResult {
  total_transactions: number
  accepted: number
  rejected: number
  anomalies: string[]
  status: string
}
