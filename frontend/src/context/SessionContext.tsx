import { createContext, useCallback, useContext, useEffect, useState } from 'react'

import { api } from '../lib/api'
import type { ApiKeySource, SessionInfoResponse } from '../types/api'

interface SessionContextValue {
  session: SessionInfoResponse | null
  loading: boolean
  error: string | null
  consentAcknowledged: boolean
  apiKeySource: ApiKeySource
  refreshSession: () => Promise<void>
  markConsentAcknowledged: () => void
  setApiKeySource: (source: ApiKeySource) => void
}

const SessionContext = createContext<SessionContextValue | null>(null)

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<SessionInfoResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refreshSession = useCallback(async () => {
    try {
      setError(null)
      const info = await api.getSession()
      setSession(info)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not initialize session.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshSession()
  }, [refreshSession])

  const markConsentAcknowledged = useCallback(() => {
    setSession((prev) =>
      prev ? { ...prev, consent_acknowledged: true } : prev,
    )
  }, [])

  const setApiKeySource = useCallback((source: ApiKeySource) => {
    setSession((prev) =>
      prev ? { ...prev, api_key_source: source } : prev,
    )
  }, [])

  return (
    <SessionContext.Provider
      value={{
        session,
        loading,
        error,
        consentAcknowledged: session?.consent_acknowledged ?? false,
        apiKeySource: session?.api_key_source ?? 'none',
        refreshSession,
        markConsentAcknowledged,
        setApiKeySource,
      }}
    >
      {children}
    </SessionContext.Provider>
  )
}

export function useSession() {
  const ctx = useContext(SessionContext)
  if (!ctx) {
    throw new Error('useSession must be used inside SessionProvider')
  }
  return ctx
}
