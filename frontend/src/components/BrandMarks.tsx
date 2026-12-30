/**
 * Original vector brand marks crafted specifically for BriefReady and Xypher AI.
 */

export function BriefReadyMark({ className = 'h-8 w-8' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 36 36"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="7" fill="#31473A" />
      <path
        d="M10.5 8.25C10.5 7.42 11.17 6.75 12 6.75H20.5L25.5 11.75V27.75C25.5 28.58 24.83 29.25 24 29.25H12C11.17 29.25 10.5 28.58 10.5 27.75V8.25Z"
        fill="#FFFFFF"
      />
      <path
        d="M20.5 6.75V11.75H25.5"
        stroke="#B99A5B"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <line
        x1="13.5"
        y1="16.5"
        x2="22.5"
        y2="16.5"
        stroke="#31473A"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      <line
        x1="13.5"
        y1="20.25"
        x2="19.5"
        y2="20.25"
        stroke="#31473A"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      <path
        d="M13.75 24.25L15.4 25.9L18.75 22.55"
        stroke="#B99A5B"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function XypherLogo({ className = 'h-5 w-5' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 28 28"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <path
        d="M4.5 5L11.2 14L4.5 23H8.6L14 15.8L19.4 23H23.5L16.8 14L23.5 5H19.4L14 12.2L8.6 5H4.5Z"
        fill="#31473A"
      />
      <path
        d="M14 11.4L16.6 14L14 16.6L11.4 14L14 11.4Z"
        fill="#B99A5B"
      />
    </svg>
  )
}
