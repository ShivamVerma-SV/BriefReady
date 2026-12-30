import { useEffect, useId, useRef } from 'react'

interface ConfirmDialogProps {
  open: boolean
  title: string
  description: string
  confirmLabel: string
  cancelLabel?: string
  destructive?: boolean
  loading?: boolean
  children?: React.ReactNode
  confirmDisabled?: boolean
  onConfirm: () => void
  onCancel: () => void
}

/**
 * Accessible modal confirmation dialog built on the native <dialog> element.
 * Uses showModal() for native top-layer rendering, inert background, focus return,
 * and Esc dismissal without redundant ARIA roles or manual focus traps.
 */
export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel = 'Cancel',
  destructive = false,
  loading = false,
  children,
  confirmDisabled = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const descId = useId()

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return

    if (open && !dialog.open) {
      dialog.showModal()
    } else if (!open && dialog.open) {
      dialog.close()
    }
  }, [open])

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return

    const handleCancel = (event: Event) => {
      event.preventDefault()
      if (!loading) {
        onCancel()
      }
    }

    dialog.addEventListener('cancel', handleCancel)
    return () => dialog.removeEventListener('cancel', handleCancel)
  }, [loading, onCancel])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      aria-describedby={descId}
      className="p-0"
    >
      <div className="p-6">
        <h1 id={titleId} className="font-editorial text-2xl text-[var(--ink-primary)]">
          {title}
        </h1>
        <p id={descId} className="mt-2.5 text-sm leading-relaxed text-[var(--ink-secondary)]">
          {description}
        </p>

        {children && <div className="mt-4">{children}</div>}

        <div className="mt-6 flex flex-wrap items-center justify-end gap-3 border-t border-[var(--border-subtle)] pt-4">
          <button
            type="button"
            autoFocus={destructive}
            disabled={loading}
            onClick={onCancel}
            className="rounded-md border border-[var(--border-subtle)] bg-white px-4 py-2 text-sm font-medium text-[var(--ink-primary)] transition hover:bg-[var(--surface-mint)] disabled:opacity-50"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            disabled={loading || confirmDisabled}
            onClick={onConfirm}
            className={
              destructive
                ? 'rounded-md bg-[#8E2F2F] px-4 py-2 text-sm font-medium text-white transition hover:bg-[#732424] disabled:cursor-not-allowed disabled:opacity-50'
                : 'rounded-md bg-[var(--accent-forest)] px-4 py-2 text-sm font-medium text-white transition hover:bg-[var(--accent-forest-hover)] disabled:cursor-not-allowed disabled:opacity-50'
            }
          >
            {loading ? 'Working…' : confirmLabel}
          </button>
        </div>
      </div>
    </dialog>
  )
}
