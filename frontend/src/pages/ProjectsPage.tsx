import { useCallback, useEffect, useId, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  FolderOpen,
  Loader2,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-react'

import { ConfirmDialog } from '../components/ConfirmDialog'
import { api } from '../lib/api'
import type { ProjectSummary } from '../types/api'

function formatTimestamp(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function ProjectsPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [statusMessage, setStatusMessage] = useState<string | null>(null)

  // Rename dialog state
  const [renameTarget, setRenameTarget] = useState<ProjectSummary | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [renaming, setRenaming] = useState(false)
  const renameInputId = useId()

  // Single delete dialog state
  const [deleteTarget, setDeleteTarget] = useState<ProjectSummary | null>(null)
  const [deleting, setDeleting] = useState(false)

  // Delete all dialog state
  const [deleteAllOpen, setDeleteAllOpen] = useState(false)
  const [deleteAllConfirmText, setDeleteAllConfirmText] = useState('')
  const [deletingAll, setDeletingAll] = useState(false)
  const deleteAllInputId = useId()

  const searchInputId = useId()

  useEffect(() => {
    document.title = 'Saved Projects | BriefReady'
  }, [])

  const fetchProjects = useCallback(async (query?: string) => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.listProjects(query)
      setProjects(data.items)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load saved projects.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchProjects(searchQuery)
    }, 180)
    return () => window.clearTimeout(timer)
  }, [fetchProjects, searchQuery])

  const handleRenameConfirm = async () => {
    if (!renameTarget) return
    const trimmed = renameValue.trim()
    if (!trimmed) return
    setRenaming(true)
    setError(null)
    try {
      const updated = await api.renameProject(renameTarget.id, trimmed)
      setProjects((prev) =>
        prev.map((item) =>
          item.id === updated.id
            ? { ...item, title: updated.title, updated_at: updated.updated_at }
            : item,
        ),
      )
      setStatusMessage(`Renamed project to "${updated.title}".`)
      setRenameTarget(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not rename project.')
    } finally {
      setRenaming(false)
    }
  }

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    setError(null)
    try {
      await api.deleteProject(deleteTarget.id)
      setProjects((prev) => prev.filter((item) => item.id !== deleteTarget.id))
      setStatusMessage(`Permanently deleted "${deleteTarget.title}".`)
      setDeleteTarget(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete project.')
    } finally {
      setDeleting(false)
    }
  }

  const handleDeleteAllConfirm = async () => {
    if (deleteAllConfirmText !== 'DELETE ALL') return
    setDeletingAll(true)
    setError(null)
    try {
      const res = await api.deleteAllProjects()
      setProjects([])
      setDeleteAllOpen(false)
      setDeleteAllConfirmText('')
      setStatusMessage(`Permanently deleted ${res.deleted_count} saved project(s).`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete all projects.')
    } finally {
      setDeletingAll(false)
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col gap-4 border-b border-[var(--border-subtle)] pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--gold-dark)]">
            Project History
          </p>
          <h1 className="mt-1 font-editorial text-3xl text-[var(--ink-primary)] sm:text-4xl">
            Saved Projects
          </h1>
          <p className="mt-1.5 text-sm text-[var(--ink-secondary)]">
            Stored privately in your anonymous session (no account required). Projects remain accessible while your session is active (90-day inactivity retention).
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2.5">
          {projects.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setDeleteAllConfirmText('')
                setDeleteAllOpen(true)
              }}
              className="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-md border border-[var(--status-missing-border)] bg-white px-3.5 py-2 text-sm font-medium text-[#8E2F2F] transition hover:bg-[var(--status-missing-bg)]"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              Delete all
            </button>
          )}
          <Link
            to="/"
            className="inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-md bg-[var(--accent-forest)] px-4 py-2 text-sm font-medium text-white transition hover:bg-[var(--accent-forest-hover)]"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Brief
          </Link>
        </div>
      </div>

      {/* Search bar */}
      <search>
        <form onSubmit={(e) => e.preventDefault()} className="relative max-w-md">
          <label htmlFor={searchInputId} className="visually-hidden">
            Search saved projects
          </label>
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ink-secondary)]"
            aria-hidden="true"
          />
          <input
            id={searchInputId}
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by title, overview, or request…"
            className="w-full rounded-lg border border-[var(--border-subtle)] bg-white py-2.5 pl-10 pr-4 text-sm text-[var(--ink-primary)] placeholder:text-[var(--ink-secondary)]/70 focus:border-[var(--accent-forest)]"
          />
        </form>
      </search>

      {statusMessage && (
        <p role="status" className="rounded-lg border border-[var(--status-confirmed-border)] bg-[var(--status-confirmed-bg)] px-4 py-2.5 text-sm text-[var(--status-confirmed-ink)]">
          {statusMessage}
        </p>
      )}

      {error && (
        <p role="alert" className="rounded-lg border border-[var(--status-missing-border)] bg-[var(--status-missing-bg)] px-4 py-3 text-sm text-[var(--status-missing-ink)]">
          {error}
        </p>
      )}

      {loading ? (
        <div className="flex items-center justify-center rounded-xl border border-[var(--border-subtle)] bg-white py-16">
          <Loader2 className="h-6 w-6 animate-spin text-[var(--accent-forest)]" aria-hidden="true" />
          <span className="ml-2.5 text-sm text-[var(--ink-secondary)]">Loading saved projects…</span>
        </div>
      ) : projects.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[var(--border-strong)] bg-white px-6 py-16 text-center">
          <FolderOpen className="mx-auto h-10 w-10 text-[var(--accent-gold)]" aria-hidden="true" />
          <h2 className="mt-4 font-editorial text-2xl text-[var(--ink-primary)]">
            {searchQuery.trim() ? 'No matching projects' : 'No saved projects yet'}
          </h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-[var(--ink-secondary)]">
            {searchQuery.trim()
              ? 'Try clearing your search filter to see all saved briefs in this session.'
              : 'Analyse a client request or try Sample Mode in the workspace, then click Save Project to keep it here.'}
          </p>
          <div className="mt-6">
            <Link
              to="/"
              className="inline-flex items-center gap-2 rounded-md bg-[var(--accent-forest)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--accent-forest-hover)]"
            >
              Go to Workspace
            </Link>
          </div>
        </div>
      ) : (
        <ul className="grid gap-4 md:grid-cols-2">
          {projects.map((project) => (
            <li
              key={project.id}
              className="flex flex-col justify-between rounded-xl border border-[var(--border-subtle)] bg-white p-5 shadow-xs transition hover:border-[var(--border-strong)]"
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <Link
                    to={`/projects/${project.id}`}
                    className="font-editorial text-2xl leading-snug text-[var(--ink-primary)] hover:text-[var(--accent-forest)]"
                  >
                    {project.title}
                  </Link>
                  {project.is_demo && (
                    <span className="shrink-0 rounded-full border border-[var(--status-unclear-border)] bg-[var(--status-unclear-bg)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--status-unclear-ink)]">
                      Sample
                    </span>
                  )}
                </div>

                <p className="mt-2 line-clamp-2 text-sm leading-relaxed text-[var(--ink-secondary)]">
                  {project.description || 'No overview text yet.'}
                </p>

                <div className="mt-4 flex flex-wrap gap-2 text-xs">
                  <span className="rounded-full bg-[var(--status-confirmed-bg)] px-2.5 py-0.5 font-medium text-[var(--status-confirmed-ink)]">
                    {project.confirmed_count} Confirmed
                  </span>
                  <span className="rounded-full bg-[var(--status-unclear-bg)] px-2.5 py-0.5 font-medium text-[var(--status-unclear-ink)]">
                    {project.unclear_count} Unclear
                  </span>
                  <span className="rounded-full bg-[var(--status-missing-bg)] px-2.5 py-0.5 font-medium text-[var(--status-missing-ink)]">
                    {project.missing_count} Missing
                  </span>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border-subtle)] pt-3.5 text-xs text-[var(--ink-secondary)]">
                <div className="space-y-0.5">
                  <div>Updated {formatTimestamp(project.updated_at)}</div>
                  <div>Created {formatTimestamp(project.created_at)}</div>
                </div>

                <div className="flex items-center gap-1.5">
                  <Link
                    to={`/projects/${project.id}`}
                    className="rounded-md bg-[var(--surface-mint)] px-3 py-1.5 text-xs font-medium text-[var(--accent-forest)] hover:bg-[var(--mint-dark)]"
                  >
                    Open
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      setRenameTarget(project)
                      setRenameValue(project.title)
                    }}
                    aria-label={`Rename ${project.title}`}
                    className="rounded-md border border-[var(--border-subtle)] p-1.5 text-[var(--ink-secondary)] hover:bg-[var(--surface-canvas)] hover:text-[var(--ink-primary)]"
                  >
                    <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(project)}
                    aria-label={`Delete ${project.title}`}
                    className="rounded-md border border-[var(--border-subtle)] p-1.5 text-[var(--ink-secondary)] hover:border-[var(--status-missing-border)] hover:bg-[var(--status-missing-bg)] hover:text-[#8E2F2F]"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      {/* Rename Dialog */}
      <ConfirmDialog
        open={Boolean(renameTarget)}
        title="Rename project"
        description="Update the display title for this saved brief."
        confirmLabel="Save title"
        loading={renaming}
        confirmDisabled={!renameValue.trim()}
        onConfirm={handleRenameConfirm}
        onCancel={() => setRenameTarget(null)}
      >
        <label htmlFor={renameInputId} className="block text-xs font-semibold uppercase tracking-wide text-[var(--ink-secondary)]">
          Project title
        </label>
        <input
          id={renameInputId}
          type="text"
          maxLength={160}
          value={renameValue}
          onChange={(e) => setRenameValue(e.target.value)}
          className="mt-1.5 w-full rounded-md border border-[var(--border-strong)] px-3 py-2 text-sm text-[var(--ink-primary)] focus:border-[var(--accent-forest)]"
        />
      </ConfirmDialog>

      {/* Single Delete Dialog */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete this project?"
        description={
          deleteTarget
            ? `This will permanently delete "${deleteTarget.title}" and its saved brief data. This action cannot be undone.`
            : ''
        }
        confirmLabel="Delete permanently"
        destructive
        loading={deleting}
        onConfirm={handleDeleteConfirm}
        onCancel={() => setDeleteTarget(null)}
      />

      {/* Delete All Dialog */}
      <ConfirmDialog
        open={deleteAllOpen}
        title="Delete all saved projects?"
        description="This permanently removes every saved project belonging to your current session. Other sessions are unaffected. Type DELETE ALL to confirm."
        confirmLabel="Delete all permanently"
        destructive
        loading={deletingAll}
        confirmDisabled={deleteAllConfirmText !== 'DELETE ALL'}
        onConfirm={handleDeleteAllConfirm}
        onCancel={() => {
          setDeleteAllOpen(false)
          setDeleteAllConfirmText('')
        }}
      >
        <label htmlFor={deleteAllInputId} className="block text-xs font-semibold uppercase tracking-wide text-[var(--ink-secondary)]">
          Type DELETE ALL to confirm
        </label>
        <input
          id={deleteAllInputId}
          type="text"
          value={deleteAllConfirmText}
          onChange={(e) => setDeleteAllConfirmText(e.target.value)}
          placeholder="DELETE ALL"
          autoComplete="off"
          className="mt-1.5 w-full rounded-md border border-[var(--border-strong)] px-3 py-2 text-sm text-[var(--ink-primary)] focus:border-[#8E2F2F]"
        />
      </ConfirmDialog>
    </div>
  )
}
