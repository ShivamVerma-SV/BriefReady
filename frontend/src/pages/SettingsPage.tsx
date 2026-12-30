import { useCallback, useEffect, useId, useState } from 'react'
import { CheckCircle2, Eye, EyeOff, KeyRound, Loader2, Shield, Trash2 } from 'lucide-react'

import { ConfirmDialog } from '../components/ConfirmDialog'
import { useSession } from '../context/SessionContext'
import { api } from '../lib/api'
import type { ApiKeyStatusResponse } from '../types/api'

export function SettingsPage() {
  const { session, setApiKeySource } = useSession()
  const [status, setStatus] = useState<ApiKeyStatusResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [showKey, setShowKey] = useState(false)

  const [validating, setValidating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [removing, setRemoving] = useState(false)
  const [confirmRemoveOpen, setConfirmRemoveOpen] = useState(false)

  const [feedback, setFeedback] = useState<{
    type: 'success' | 'error'
    message: string
  } | null>(null)

  const keyInputId = useId()

  useEffect(() => {
    document.title = 'Settings | BriefReady'
  }, [])

  const loadStatus = useCallback(async () => {
    setLoading(true)
    try {
      const data = await api.getApiKeyStatus()
      setStatus(data)
      setApiKeySource(data.source)
    } catch (err) {
      setFeedback({
        type: 'error',
        message: err instanceof Error ? err.message : 'Could not load API key status.',
      })
    } finally {
      setLoading(false)
    }
  }, [setApiKeySource])

  useEffect(() => {
    void loadStatus()
  }, [loadStatus])

  const handleValidate = async () => {
    const trimmed = apiKeyInput.trim()
    if (trimmed.length < 10) {
      setFeedback({ type: 'error', message: 'Please enter a valid Gemini API key first.' })
      return
    }
    setValidating(true)
    setFeedback(null)
    try {
      const res = await api.validateApiKey(trimmed)
      setFeedback({
        type: res.valid ? 'success' : 'error',
        message: res.message,
      })
    } catch (err) {
      setFeedback({
        type: 'error',
        message: err instanceof Error ? err.message : 'Validation failed.',
      })
    } finally {
      setValidating(false)
    }
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = apiKeyInput.trim()
    if (trimmed.length < 10) {
      setFeedback({ type: 'error', message: 'Please enter a valid Gemini API key.' })
      return
    }
    setSaving(true)
    setFeedback(null)
    try {
      const updated = await api.saveApiKey(trimmed)
      setStatus(updated)
      setApiKeySource(updated.source)
      setApiKeyInput('')
      setShowKey(false)
      setFeedback({
        type: 'success',
        message:
          'Custom Gemini API key saved and encrypted for this session. It takes precedence over any server default key.',
      })
    } catch (err) {
      setFeedback({
        type: 'error',
        message: err instanceof Error ? err.message : 'Could not save API key.',
      })
    } finally {
      setSaving(false)
    }
  }

  const handleRemove = async () => {
    setRemoving(true)
    setFeedback(null)
    try {
      const updated = await api.removeApiKey()
      setStatus(updated)
      setApiKeySource(updated.source)
      setConfirmRemoveOpen(false)
      setFeedback({
        type: 'success',
        message: updated.has_default_key
          ? 'Custom session key removed. BriefReady has reverted to the default server API key.'
          : 'Custom session key removed. No API key is currently configured — Sample Mode remains available.',
      })
    } catch (err) {
      setFeedback({
        type: 'error',
        message: err instanceof Error ? err.message : 'Could not remove API key.',
      })
    } finally {
      setRemoving(false)
    }
  }

  const sourceBadge = () => {
    if (!status) return null
    if (status.source === 'custom') {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--status-confirmed-border)] bg-[var(--status-confirmed-bg)] px-3 py-1 text-xs font-medium text-[var(--status-confirmed-ink)]">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          Custom session API key ({status.custom_key_hint})
        </span>
      )
    }
    if (status.source === 'default') {
      return (
        <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border-subtle)] bg-[var(--surface-mint)] px-3 py-1 text-xs font-medium text-[var(--accent-forest)]">
          <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
          Default backend API key
        </span>
      )
    }
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--status-unclear-border)] bg-[var(--status-unclear-bg)] px-3 py-1 text-xs font-medium text-[var(--status-unclear-ink)]">
        No configured key
      </span>
    )
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 animate-fade-in">
      <div className="border-b border-[var(--border-subtle)] pb-5">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--gold-dark)]">
          Configuration
        </p>
        <h1 className="mt-1 font-editorial text-3xl text-[var(--ink-primary)] sm:text-4xl">
          API Key Settings
        </h1>
        <p className="mt-1.5 text-sm text-[var(--ink-secondary)]">
          Manage the Google Gemini API key used for live project analyses in your isolated session.
        </p>
      </div>

      {/* Current Status Card */}
      <section className="rounded-xl border border-[var(--border-subtle)] bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-editorial text-2xl text-[var(--ink-primary)]">
              Current Status
            </h2>
            <p className="mt-1 text-xs text-[var(--ink-secondary)]">
              Model: <code>{status?.model ?? session?.gemini_model ?? 'Configured via server GEMINI_MODEL'}</code>
            </p>
          </div>
          {loading ? (
            <Loader2 className="h-5 w-5 animate-spin text-[var(--accent-forest)]" aria-hidden="true" />
          ) : (
            sourceBadge()
          )}
        </div>

        {status?.has_custom_key && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-canvas)] px-4 py-3 text-sm">
            <span className="text-[var(--ink-secondary)]">
              Stored custom key <code className="text-[var(--ink-primary)]">{status.custom_key_hint}</code> (raw value is never returned).
            </span>
            <button
              type="button"
              onClick={() => setConfirmRemoveOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--status-missing-border)] bg-white px-3 py-1.5 text-xs font-medium text-[#8E2F2F] hover:bg-[var(--status-missing-bg)]"
            >
              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              Remove custom key
            </button>
          </div>
        )}
      </section>

      {/* Add / Replace Key Form */}
      <section className="rounded-xl border border-[var(--border-subtle)] bg-white p-6 shadow-xs">
        <h2 className="font-editorial text-2xl text-[var(--ink-primary)]">
          {status?.has_custom_key ? 'Replace Custom Gemini API Key' : 'Add Custom Gemini API Key'}
        </h2>
        <p className="mt-1.5 text-sm text-[var(--ink-secondary)]">
          If you provide your own key, it takes precedence over any default server key. If a custom key fails, BriefReady will <strong>not</strong> silently fall back to the default key.
        </p>

        <form onSubmit={handleSave} className="mt-5 space-y-4">
          <div>
            <label htmlFor={keyInputId} className="block text-sm font-medium text-[var(--ink-primary)]">
              Gemini API Key
            </label>
            <div className="mt-1.5 flex items-center gap-2">
              <div className="relative flex-1">
                <input
                  id={keyInputId}
                  name="gemini_api_key"
                  type={showKey ? 'text' : 'password'}
                  value={apiKeyInput}
                  onChange={(e) => setApiKeyInput(e.target.value)}
                  autoComplete="off"
                  autoCorrect="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  placeholder="Enter your Google Gemini API key"
                  aria-describedby={`${keyInputId}-help`}
                  className="w-full rounded-md border border-[var(--border-strong)] bg-[var(--surface-canvas)]/50 px-3.5 py-2.5 pr-11 text-sm text-[var(--ink-primary)] focus:border-[var(--accent-forest)] focus:bg-white"
                />
                <button
                  type="button"
                  onClick={() => setShowKey((prev) => !prev)}
                  aria-pressed={showKey}
                  aria-label={showKey ? 'Hide API key' : 'Show API key'}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[var(--ink-secondary)] hover:bg-[var(--surface-mint)] hover:text-[var(--ink-primary)]"
                >
                  {showKey ? (
                    <EyeOff className="h-4 w-4" aria-hidden="true" />
                  ) : (
                    <Eye className="h-4 w-4" aria-hidden="true" />
                  )}
                </button>
              </div>
            </div>
            <p id={`${keyInputId}-help`} className="mt-1.5 text-xs text-[var(--ink-secondary)]">
              The input is cleared immediately after saving. Keys are never stored in browser storage.
            </p>
          </div>

          {feedback && (
            <p
              role={feedback.type === 'error' ? 'alert' : 'status'}
              className={`rounded-lg border px-4 py-3 text-sm ${
                feedback.type === 'success'
                  ? 'border-[var(--status-confirmed-border)] bg-[var(--status-confirmed-bg)] text-[var(--status-confirmed-ink)]'
                  : 'border-[var(--status-missing-border)] bg-[var(--status-missing-bg)] text-[var(--status-missing-ink)]'
              }`}
            >
              {feedback.message}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="button"
              disabled={validating || saving}
              onClick={handleValidate}
              className="inline-flex items-center gap-2 rounded-md border border-[var(--border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--ink-primary)] hover:bg-[var(--surface-mint)] disabled:opacity-50"
            >
              {validating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Validating…
                </>
              ) : (
                'Validate key'
              )}
            </button>

            <button
              type="submit"
              disabled={saving || validating}
              className="inline-flex items-center gap-2 rounded-md bg-[var(--accent-forest)] px-5 py-2 text-sm font-medium text-white hover:bg-[var(--accent-forest-hover)] disabled:opacity-50"
            >
              {saving ? 'Saving…' : status?.has_custom_key ? 'Replace key' : 'Save key'}
            </button>
          </div>
        </form>
      </section>

      {/* Security Summary */}
      <section className="rounded-xl border border-[var(--border-subtle)] bg-[var(--surface-mint)]/55 p-6">
        <div className="flex items-center gap-2 text-sm font-semibold text-[var(--accent-forest)]">
          <Shield className="h-4 w-4 text-[var(--accent-gold)]" aria-hidden="true" />
          How your key is protected
        </div>
        <ul className="mt-3 list-disc space-y-1.5 pl-5 text-xs leading-relaxed text-[var(--ink-secondary)]">
          <li>Encrypted at rest in MySQL using AES-256-GCM with a fresh random nonce and session-bound AAD.</li>
          <li>Never stored in <code>localStorage</code>, <code>sessionStorage</code>, <code>IndexedDB</code>, or JavaScript-readable cookies.</li>
          <li>Never logged or returned raw from any API endpoint.</li>
          <li>Protected by CSRF verification and an anonymous HttpOnly, SameSite session cookie.</li>
        </ul>
      </section>

      <ConfirmDialog
        open={confirmRemoveOpen}
        title="Remove custom API key?"
        description={
          status?.has_default_key
            ? 'Removing your custom key will permanently delete it from your session and revert BriefReady to the server default API key.'
            : 'Removing your custom key will permanently delete it from your session. Sample Mode will remain available.'
        }
        confirmLabel="Remove key"
        destructive
        loading={removing}
        onConfirm={handleRemove}
        onCancel={() => setConfirmRemoveOpen(false)}
      />
    </div>
  )
}
