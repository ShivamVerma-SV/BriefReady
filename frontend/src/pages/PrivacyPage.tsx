import { useEffect, useState } from 'react'

import { DisclosureContent } from '../components/DisclosureContent'
import { useSession } from '../context/SessionContext'
import { api } from '../lib/api'
import type { ConsentStatusResponse } from '../types/api'

export function PrivacyPage() {
  const { session, markConsentAcknowledged } = useSession()
  const [status, setStatus] = useState<ConsentStatusResponse | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'Privacy & AI Disclosure | BriefReady'
    api
      .getConsentStatus()
      .then(setStatus)
      .catch(() => {
        // Keep page readable even if offline
      })
  }, [])

  const handleAcknowledge = async () => {
    setSubmitting(true)
    setError(null)
    try {
      const updated = await api.acknowledgeConsent(true, status?.disclosure_version)
      setStatus(updated)
      markConsentAcknowledged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record acknowledgement.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <DisclosureContent
      mode="page"
      version={status?.disclosure_version ?? session?.disclosure_version ?? '2026-12-v1'}
      geminiModel={status?.gemini_model ?? session?.gemini_model ?? null}
      alreadyAcknowledged={status?.acknowledged ?? session?.consent_acknowledged ?? false}
      acknowledgedAt={status?.acknowledged_at ?? null}
      onAcknowledge={handleAcknowledge}
      submitting={submitting}
      submitError={error}
    />
  )
}
