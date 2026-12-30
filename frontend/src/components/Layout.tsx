import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { FolderKanban, KeyRound, Menu, ShieldCheck, X } from 'lucide-react'

import { BriefReadyMark, XypherLogo } from './BrandMarks'
import { useSession } from '../context/SessionContext'

const NAV_ITEMS = [
  { to: '/', label: 'Workspace', end: true },
  { to: '/projects', label: 'Saved Projects', icon: FolderKanban },
  { to: '/settings', label: 'Settings', icon: KeyRound },
  { to: '/privacy', label: 'Privacy & AI', icon: ShieldCheck },
]

export function Layout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const { apiKeySource } = useSession()

  const keyLabel =
    apiKeySource === 'custom'
      ? 'Custom key'
      : apiKeySource === 'default'
        ? 'Server key'
        : 'Sample mode ready'

  return (
    <div className="flex min-h-screen flex-col bg-[var(--surface-canvas)] text-[var(--ink-primary)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="sticky top-0 z-40 border-b border-[var(--border-subtle)] bg-white/95 backdrop-blur-sm no-print">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <Link
            to="/"
            className="flex items-center gap-3 text-[var(--ink-primary)] no-underline"
            onClick={() => setMobileMenuOpen(false)}
          >
            <BriefReadyMark className="h-9 w-9 shrink-0" />
            <div className="flex flex-col leading-tight">
              <span className="font-editorial text-xl tracking-tight text-[var(--accent-forest)]">
                BriefReady
              </span>
              <span className="text-[11px] font-medium tracking-wide text-[var(--ink-secondary)]">
                Clarity before code.
              </span>
            </div>
          </Link>

          <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `rounded-md px-3.5 py-2 text-sm font-medium transition ${
                    isActive
                      ? 'bg-[var(--surface-mint)] text-[var(--accent-forest)]'
                      : 'text-[var(--ink-secondary)] hover:bg-[var(--surface-canvas)] hover:text-[var(--ink-primary)]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-3">
            <Link
              to="/settings"
              className="hidden items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[var(--surface-mint)]/70 px-3 py-1.5 text-xs font-medium text-[var(--accent-forest)] transition hover:border-[var(--accent-gold)] lg:inline-flex"
              aria-label={`Gemini API status: ${keyLabel}. Open Settings.`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  apiKeySource === 'none' ? 'bg-[var(--accent-gold)]' : 'bg-[#2E7D52]'
                }`}
                aria-hidden="true"
              />
              {keyLabel}
            </Link>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-nav"
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-[var(--border-subtle)] text-[var(--ink-primary)] transition hover:bg-[var(--surface-mint)] md:hidden"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <nav
            id="mobile-nav"
            aria-label="Mobile"
            className="border-t border-[var(--border-subtle)] bg-white px-4 pb-4 pt-2 md:hidden"
          >
            <ul className="flex flex-col gap-1">
              {NAV_ITEMS.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.end}
                    onClick={() => setMobileMenuOpen(false)}
                    className={({ isActive }) =>
                      `block rounded-md px-3.5 py-2.5 text-sm font-medium transition ${
                        isActive
                          ? 'bg-[var(--surface-mint)] text-[var(--accent-forest)]'
                          : 'text-[var(--ink-secondary)] hover:bg-[var(--surface-canvas)] hover:text-[var(--ink-primary)]'
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
            <div className="mt-3 border-t border-[var(--border-subtle)] pt-3 text-xs text-[var(--ink-secondary)]">
              API Status: <span className="font-medium text-[var(--accent-forest)]">{keyLabel}</span>
            </div>
          </nav>
        )}
      </header>

      <main id="main-content" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
        <Outlet />
      </main>

      <footer className="border-t border-[var(--border-subtle)] bg-white no-print">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-6 text-xs text-[var(--ink-secondary)] sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div className="flex items-center gap-2.5">
            <XypherLogo className="h-4 w-4 shrink-0" />
            <span>
              <strong className="font-semibold text-[var(--ink-primary)]">Xypher AI</strong> · BriefReady
              <span className="mx-2 text-[var(--border-strong)]">|</span>
              Evidence before certainty.
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <span>Powered by Google Gemini API (opt-in)</span>
            <Link to="/privacy" className="underline decoration-[var(--accent-gold)] underline-offset-4 hover:text-[var(--accent-forest)]">
              Privacy &amp; AI Disclosure
            </Link>
            <Link to="/settings" className="hover:text-[var(--accent-forest)]">
              API Key Settings
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
