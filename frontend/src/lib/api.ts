import type {
  AnalysisResult,
  AnalyzeResponse,
  ApiErrorPayload,
  ApiKeyStatusResponse,
  ApiKeyValidationResponse,
  ConsentStatusResponse,
  DeleteAllResponse,
  ProjectListResponse,
  ProjectResponse,
  SessionInfoResponse,
} from '../types/api'

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

let memoryCsrfToken: string | null = null

export class ApiClientError extends Error {
  code: string
  status: number
  details: Record<string, unknown>

  constructor(
    message: string,
    code = 'api_error',
    status = 500,
    details: Record<string, unknown> = {},
  ) {
    super(message)
    this.name = 'ApiClientError'
    this.code = code
    this.status = status
    this.details = details
  }
}

export function setCsrfToken(token: string | null): void {
  memoryCsrfToken = token
}

function readCsrfCookie(): string | null {
  if (typeof document === 'undefined') return null
  const match = document.cookie.match(/(?:^|;\s*)briefready_csrf=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : null
}

function getCsrfToken(): string | null {
  return readCsrfCookie() || memoryCsrfToken
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method ?? 'GET').toUpperCase()
  const headers = new Headers(options.headers)

  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = getCsrfToken()
    if (csrf) {
      headers.set('X-CSRF-Token', csrf)
    }
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      method,
      headers,
      credentials: 'include',
    })
  } catch {
    throw new ApiClientError(
      'Unable to reach the BriefReady server. Please check your connection and try again.',
      'network_error',
      0,
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  let data: unknown = null
  const text = await response.text()
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    const errPayload = (data ?? {}) as ApiErrorPayload
    const code = errPayload.error?.code ?? 'http_error'
    const message =
      errPayload.error?.message ??
      `Request failed (${response.status}). Please try again.`
    const details = errPayload.error?.details ?? {}
    throw new ApiClientError(message, code, response.status, details)
  }

  return data as T
}

export const api = {
  async getSession(): Promise<SessionInfoResponse> {
    const info = await request<SessionInfoResponse>('/api/v1/session')
    setCsrfToken(info.csrf_token)
    return info
  },

  getSampleRequest(): Promise<{ sample_request: string }> {
    return request<{ sample_request: string }>('/api/v1/analyze/sample-request')
  },

  analyze(projectRequest: string): Promise<AnalyzeResponse> {
    return request<AnalyzeResponse>('/api/v1/analyze', {
      method: 'POST',
      body: JSON.stringify({ project_request: projectRequest }),
    })
  },

  analyzeDemo(): Promise<AnalyzeResponse> {
    return request<AnalyzeResponse>('/api/v1/analyze/demo', {
      method: 'POST',
    })
  },

  listProjects(query?: string): Promise<ProjectListResponse> {
    const suffix = query?.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''
    return request<ProjectListResponse>(`/api/v1/projects${suffix}`)
  },

  getProject(id: string): Promise<ProjectResponse> {
    return request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(id)}`)
  },

  createProject(payload: {
    title: string
    original_request: string
    analysis: AnalysisResult
    is_demo: boolean
  }): Promise<ProjectResponse> {
    return request<ProjectResponse>('/api/v1/projects', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateProject(
    id: string,
    payload: {
      title: string
      original_request?: string
      analysis: AnalysisResult
    },
  ): Promise<ProjectResponse> {
    return request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  renameProject(id: string, title: string): Promise<ProjectResponse> {
    return request<ProjectResponse>(`/api/v1/projects/${encodeURIComponent(id)}/rename`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    })
  },

  deleteProject(id: string): Promise<void> {
    return request<void>(`/api/v1/projects/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    })
  },

  deleteAllProjects(): Promise<DeleteAllResponse> {
    return request<DeleteAllResponse>('/api/v1/projects', {
      method: 'DELETE',
    })
  },

  getApiKeyStatus(): Promise<ApiKeyStatusResponse> {
    return request<ApiKeyStatusResponse>('/api/v1/settings/api-key')
  },

  validateApiKey(apiKey: string): Promise<ApiKeyValidationResponse> {
    return request<ApiKeyValidationResponse>('/api/v1/settings/api-key/validate', {
      method: 'POST',
      body: JSON.stringify({ api_key: apiKey }),
    })
  },

  saveApiKey(apiKey: string): Promise<ApiKeyStatusResponse> {
    return request<ApiKeyStatusResponse>('/api/v1/settings/api-key', {
      method: 'PUT',
      body: JSON.stringify({ api_key: apiKey }),
    })
  },

  removeApiKey(): Promise<ApiKeyStatusResponse> {
    return request<ApiKeyStatusResponse>('/api/v1/settings/api-key', {
      method: 'DELETE',
    })
  },

  getConsentStatus(): Promise<ConsentStatusResponse> {
    return request<ConsentStatusResponse>('/api/v1/consent')
  },

  acknowledgeConsent(acknowledged: boolean, disclosureVersion?: string): Promise<ConsentStatusResponse> {
    return request<ConsentStatusResponse>('/api/v1/consent/acknowledge', {
      method: 'POST',
      body: JSON.stringify({
        acknowledged,
        disclosure_version: disclosureVersion,
      }),
    })
  },
}
