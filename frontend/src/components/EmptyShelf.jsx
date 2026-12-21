/**
 * Friendly hand-drawn line illustration of an empty shelf.
 */
export default function EmptyShelf({ title = "Nothing on this shelf yet.", body = "When someone leaves an item here, we'll pin it right up." }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-10 px-6 space-y-3">
      <svg
        width="168"
        height="88"
        viewBox="0 0 168 88"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="text-ink/55 dark:text-ink-dark/50"
      >
        <path
          d="M14 58C52 56.5 112 58.5 154 57"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path d="M30 58L24 76" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M138 58L144 76" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
        <path
          d="M44 57C44 43 45 31 44 22C51 21 57 22 61 23C60 34 60 46 60 57"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray="3 4"
        />
        <circle cx="112" cy="40" r="14" stroke="currentColor" strokeWidth="1.8" strokeDasharray="3 4" />
        <path d="M107 40H117" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" opacity="0.6" />
        <path d="M80 28C82 24 88 24 90 28" stroke="#B4472A" strokeWidth="1.8" strokeLinecap="round" opacity="0.7" />
      </svg>
      <p className="font-display text-lg font-semibold text-ink dark:text-ink-dark">{title}</p>
      <p className="text-sm text-ink/70 dark:text-ink-dark/70 max-w-sm">{body}</p>
    </div>
  );
}
