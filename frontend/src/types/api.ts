export type ApiKeySource = 'custom' | 'default' | 'none'

export type DeliverableStatus = 'pending' | 'in_progress' | 'completed'

export type QuestionPriority = 'high' | 'medium' | 'low'

export interface ConfirmedFinding {
  id: string
  requirement: string
  source_quote: string
  explanation: string
}

export interface UnclearFinding {
  id: string
  requirement: string
  source_quote: string
  why_unclear: string
  clarification_needed: string
}

export interface MissingFinding {
  id: string
  field: string
  reason: string
  status: 'To be confirmed'
}

export interface AssumptionItem {
  id: string
  assumption: string
  risk: string
  needs_review: boolean
}

export interface PotentialContradiction {
  id: string
  summary: string
  evidence_a: string
  evidence_b: string
  review_prompt: string
}

export interface DeliverableItem {
  id: string
  title: string
  description: string
  completion_status: DeliverableStatus
}

export interface ClientQuestion {
  id: string
  question: string
  related_requirement: string
  priority: QuestionPriority
}

export interface AnalysisResult {
  project_title: string
  project_overview: string
  confirmed: ConfirmedFinding[]
  unclear: UnclearFinding[]
  missing: MissingFinding[]
  assumptions: AssumptionItem[]
  contradictions: PotentialContradiction[]
  deliverables: DeliverableItem[]
  client_questions: ClientQuestion[]
}

export interface EvidenceStats {
  confirmed_verified: number
  confirmed_downgraded: number
  confirmed_rejected: number
  unclear_verified: number
  unclear_unverified_quote: number
}

export interface AnalyzeResponse {
  original_request: string
  analysis: AnalysisResult
  is_demo: boolean
  label: string | null
  provider: string
  model: string | null
  api_key_source: ApiKeySource
  warnings: string[]
  evidence_stats: EvidenceStats
}

export interface ProjectSummary {
  id: string
  title: string
  description: string
  is_demo: boolean
  confirmed_count: number
  unclear_count: number
  missing_count: number
  created_at: string
  updated_at: string
}

export interface ProjectResponse {
  id: string
  title: string
  description: string
  original_request: string
  analysis: AnalysisResult
  is_demo: boolean
  created_at: string
  updated_at: string
}

export interface ProjectListResponse {
  items: ProjectSummary[]
  total: number
}

export interface DeleteAllResponse {
  deleted_count: number
}

export interface ApiKeyStatusResponse {
  source: ApiKeySource
  configured: boolean
  has_custom_key: boolean
  has_default_key: boolean
  custom_key_hint: string | null
  custom_key_updated_at: string | null
  model: string
}

export interface ApiKeyValidationResponse {
  valid: boolean
  message: string
  error_code: string | null
}

export interface DisclosureLink {
  label: string
  url: string
}

export interface ConsentStatusResponse {
  disclosure_version: string
  acknowledged: boolean
  acknowledged_at: string | null
  gemini_model: string
  links: DisclosureLink[]
}

export interface SessionInfoResponse {
  session_active: boolean
  expires_at: string
  csrf_token: string
  retention_policy_days: number
  consent_acknowledged: boolean
  disclosure_version: string
  api_key_source: ApiKeySource
  gemini_model: string
}

export interface ApiErrorPayload {
  error?: {
    code?: string
    message?: string
    details?: Record<string, unknown>
  }
}
