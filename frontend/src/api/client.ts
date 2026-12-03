import type {
  BusinessRule,
  HealthResponse,
  InventoryItem,
  LegacyCommandResponse,
  MutationSpec,
  OperationResult,
  ReconciliationResult,
  Transaction,
  VerificationReport,
} from '../types/api'

const BASE = (import.meta as { env?: { VITE_API_BASE?: string } }).env?.VITE_API_BASE ?? ''  // proxied in dev, absolute in prod

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API error ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

// ---- Health ----
export const getHealth = () => request<HealthResponse>('/health')

// ---- Legacy ----
export const legacyCommand = (command: string, reset = false) =>
  request<LegacyCommandResponse>('/api/legacy/command', {
    method: 'POST',
    body: JSON.stringify({ command, reset }),
  })

export const legacyReset = () =>
  request<{ status: string; output: string }>('/api/legacy/reset', { method: 'POST' })

export const legacyItems = (location?: string) =>
  request<{ items: InventoryItem[] }>(
    `/api/legacy/items${location ? `?location=${location}` : ''}`,
  )

// ---- Modern ----
export const modernItems = (location?: string) =>
  request<{ items: InventoryItem[] }>(
    `/api/modern/items${location ? `?location=${location}` : ''}`,
  )

export const modernTransactions = (limit = 20) =>
  request<{ transactions: Transaction[] }>(`/api/modern/transactions?limit=${limit}`)

export const modernReconcile = () =>
  request<ReconciliationResult>('/api/modern/reconcile')

export const modernReceive = (item_id: string, quantity: number, location: string) =>
  request<OperationResult>('/api/modern/receive', {
    method: 'POST',
    body: JSON.stringify({ item_id, quantity, location }),
  })

export const modernIssue = (item_id: string, quantity: number, location: string) =>
  request<OperationResult>('/api/modern/issue', {
    method: 'POST',
    body: JSON.stringify({ item_id, quantity, location }),
  })

export const modernTransfer = (
  item_id: string,
  quantity: number,
  location_from: string,
  location_to: string,
) =>
  request<OperationResult>('/api/modern/transfer', {
    method: 'POST',
    body: JSON.stringify({ item_id, quantity, location_from, location_to }),
  })

export const modernReset = () =>
  request<{ status: string }>('/api/modern/reset', { method: 'POST' })

// ---- Verification ----
export const runVerification = (scenarioIds?: string[]) =>
  request<VerificationReport>('/api/verify/run', {
    method: 'POST',
    body: JSON.stringify({ scenario_ids: scenarioIds ?? null, fresh_engines: true }),
  })

export const getScenarios = () =>
  request<{ version: string; scenarios: { id: string; description: string; rules: string[]; expected_outcome: string }[] }>(
    '/api/verify/scenarios',
  )

// ---- Mutations ----
export const listMutations = () =>
  request<{ mutations: MutationSpec[]; active: string[] }>('/api/mutations/list')

export const activateMutation = (mutation_id: string) =>
  request<{ activated: string; active: string[] }>('/api/mutations/activate', {
    method: 'POST',
    body: JSON.stringify({ mutation_id }),
  })

export const deactivateMutation = (mutation_id: string) =>
  request<{ deactivated: string; active: string[] }>('/api/mutations/deactivate', {
    method: 'POST',
    body: JSON.stringify({ mutation_id }),
  })

export const clearMutations = () =>
  request<{ status: string; active: string[] }>('/api/mutations/clear', { method: 'POST' })

// ---- Business Rules ----
export const getRules = () =>
  request<{ rules: BusinessRule[] }>('/api/rules')

// ---- Report ----
export const generateReport = () =>
  request<Record<string, unknown>>('/api/report/generate', { method: 'POST' })
