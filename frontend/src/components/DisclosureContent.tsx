import { useId, useState } from 'react'
import { ExternalLink, ShieldCheck } from 'lucide-react'

const GOOGLE_LINKS = [
  {
    label: 'Gemini API Additional Terms of Service',
    url: 'https://ai.google.dev/gemini-api/terms',
  },
  {
    label: 'Google Privacy Policy',
    url: 'https://policies.google.com/privacy',
  },
  {
    label: 'Google APIs Terms of Service',
    url: 'https://developers.google.com/terms',
  },
]

interface DisclosureContentProps {
  version: string
  geminiModel?: string | null
  alreadyAcknowledged: boolean
  acknowledgedAt: string | null
  onAcknowledge?: () => Promise<void>
  submitting?: boolean
  submitError?: string | null
  cancelLabel?: string
  onCancel?: () => void
  mode: 'gate' | 'page'
}

export function DisclosureContent({
  version,
  geminiModel,
  alreadyAcknowledged,
  acknowledgedAt,
  onAcknowledge,
  submitting = false,
  submitError = null,
  cancelLabel = 'Return to workspace',
  onCancel,
  mode,
}: DisclosureContentProps) {
  const [checked, setChecked] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)
  const checkboxId = useId()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!checked) {
      setLocalError('Please check the acknowledgement box before continuing.')
      return
    }
    setLocalError(null)
    if (onAcknowledge) {
      await onAcknowledge()
    }
  }

  const formattedDate = acknowledgedAt
    ? new Date(acknowledgedAt).toLocaleString(undefined, {
        dateStyle: 'medium',
        timeStyle: 'short',
      })
    : null

  return (
    <article className="mx-auto max-w-3xl animate-fade-in rounded-xl border border-[var(--border-subtle)] bg-white p-6 shadow-xs sm:p-10">
      <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--gold-dark)]">
        <ShieldCheck className="h-4 w-4 text-[var(--accent-gold)]" aria-hidden="true" />
        Privacy &amp; AI Processing Disclosure · Version {version}
      </div>

      <h1 className="mt-3 font-editorial text-3xl leading-tight text-[var(--ink-primary)] sm:text-4xl">
        {mode === 'gate'
          ? 'Before sending your request to Gemini'
          : 'Privacy & AI Disclosure'}
      </h1>

      <p className="mt-3 text-sm leading-relaxed text-[var(--ink-secondary)]">
        BriefReady is committed to transparent, responsible use of external AI services. Please review how your project request text and API credentials are handled before running a live analysis.
      </p>

      <div className="mt-8 space-y-5 border-t border-[var(--border-subtle)] pt-6 text-sm leading-relaxed text-[var(--ink-primary)]">
        <section>
          <h2 className="font-editorial text-xl text-[var(--accent-forest)]">
            How Google Gemini processes your request
          </h2>
          <ul className="mt-2.5 list-disc space-y-2 pl-5 text-[var(--ink-secondary)]">
            <li>
              BriefReady uses <strong>Google&apos;s Gemini API</strong> exclusively from the backend server to extract structured requirements, ambiguities, missing decisions, deliverables, and clarification questions.
            </li>
            <li>
              Active configured model:{' '}
              {geminiModel ? (
                <code className="rounded bg-[var(--surface-mint)] px-1.5 py-0.5 font-medium text-[var(--accent-forest)]">
                  {geminiModel}
                </code>
              ) : (
                <span>loaded dynamically from the server&apos;s <code>GEMINI_MODEL</code> configuration</span>
              )}
              . If the server administrator changes <code>GEMINI_MODEL</code> in <code>.env</code>, this disclosure updates automatically.
            </li>
            <li>
              When you click <strong>Analyse with Gemini</strong>, the project request text you submit is transmitted to Google for AI processing.
            </li>
            <li>
              Data handling by Google depends on the applicable Google API usage terms and billing tier of the active API key. Unpaid (free-tier) API usage may have different data-use and logging practices from paid API usage.
            </li>
            <li>
              <strong>Sample / Demo mode</strong> does <em>not</em> transmit your request or sample text to Google Gemini and works without an API key or disclosure acknowledgement.
            </li>
          </ul>
        </section>

        <section>
          <h2 className="font-editorial text-xl text-[var(--accent-forest)]">
            What you should not submit
          </h2>
          <p className="mt-2 text-[var(--ink-secondary)]">
            Do not submit confidential trade secrets, passwords, credentials, regulated health/financial data, or sensitive personal information in a project request. Use anonymised summaries when reviewing sensitive client enquiries.
          </p>
        </section>

        <section>
          <h2 className="font-editorial text-xl text-[var(--accent-forest)]">
            Retention, sessions, and API credentials
          </h2>
          <ul className="mt-2.5 list-disc space-y-2 pl-5 text-[var(--ink-secondary)]">
            <li>
              BriefReady does not intend to retain project content beyond the Saved Projects feature and its documented session retention policy (anonymous sessions expire after 90 days of inactivity; saved projects are never silently deleted solely on cookie expiry and can be permanently deleted individually or all at once from Saved Projects).
            </li>
            <li>
              All Gemini API credentials are handled exclusively server-side. Custom session keys are encrypted at rest with AES-256-GCM, bound to your anonymous HttpOnly session, and never returned to the browser or stored in <code>localStorage</code>.
            </li>
            <li>
              Note that acknowledging BriefReady&apos;s disclosure confirms you understand how BriefReady handles and transmits your text; it does <strong>not</strong> constitute acceptance of Google&apos;s terms on Google&apos;s behalf.
            </li>
          </ul>
        </section>

        <section className="rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-mint)]/60 p-4">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-forest)]">
            Applicable Google Terms &amp; Policies
          </h2>
          <ul className="mt-2.5 space-y-2">
            {GOOGLE_LINKS.map((link) => (
              <li key={link.url}>
                <a
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-sm font-medium text-[var(--accent-forest)] underline decoration-[var(--accent-gold)] underline-offset-4 hover:text-[var(--forest-deep)]"
                >
                  {link.label}
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {alreadyAcknowledged ? (
        <div className="mt-8 rounded-lg border border-[var(--status-confirmed-border)] bg-[var(--status-confirmed-bg)] px-4 py-3 text-sm text-[var(--status-confirmed-ink)]">
          <strong>Acknowledged.</strong> Disclosure version <code>{version}</code> was acknowledged in this session
          {formattedDate ? ` on ${formattedDate}.` : '.'}
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="mt-8 border-t border-[var(--border-subtle)] pt-6">
          <div className="flex items-start gap-3 rounded-lg border border-[var(--border-strong)] bg-[var(--surface-canvas)] p-4">
            <input
              id={checkboxId}
              type="checkbox"
              checked={checked}
              onChange={(e) => {
                setChecked(e.target.checked)
                if (e.target.checked) setLocalError(null)
              }}
              aria-describedby={localError || submitError ? `${checkboxId}-error` : undefined}
              className="mt-0.5 h-5 w-5 shrink-0 accent-[#31473A]"
            />
            <label htmlFor={checkboxId} className="text-sm leading-relaxed text-[var(--ink-primary)] cursor-pointer">
              I understand that my submitted project request will be transmitted to Google&apos;s Gemini API for AI processing, I will not submit confidential or sensitive personal data, and I have reviewed the disclosure above.
            </label>
          </div>

          {(localError || submitError) && (
            <p
              id={`${checkboxId}-error`}
              role="alert"
              className="mt-3 text-sm font-medium text-[#8E2F2F]"
            >
              {localError || submitError}
            </p>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-end gap-3">
            {onCancel && (
              <button
                type="button"
                onClick={onCancel}
                className="rounded-md border border-[var(--border-subtle)] bg-white px-4 py-2.5 text-sm font-medium text-[var(--ink-primary)] transition hover:bg-[var(--surface-mint)]"
              >
                {cancelLabel}
              </button>
            )}
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-[var(--accent-forest)] px-5 py-2.5 text-sm font-medium text-white transition hover:bg-[var(--accent-forest-hover)] disabled:opacity-50"
            >
              {submitting ? 'Recording acknowledgement…' : 'Acknowledge & Continue'}
            </button>
          </div>
        </form>
      )}
    </article>
  )
}
