export default function PaletteBar({ palette }) {
  if (!palette || palette.length === 0) return null;

  return (
    <div className="space-y-1.5">
      <div className="flex h-4 w-full ui-ctrl overflow-hidden border border-kraft-line dark:border-[#443b31]">
        {palette.map((c, idx) => (
          <div
            key={`${c.hex}-${idx}`}
            style={{ width: `${Math.max(6, Math.round((c.share || 0.33) * 100))}%`, backgroundColor: c.hex }}
            title={`${c.hex} (${Math.round((c.share || 0) * 100)}%)`}
          />
        ))}
      </div>
      <div className="flex flex-wrap gap-2.5 text-[11px] text-ink/70 dark:text-ink-dark/70">
        {palette.map((c, idx) => (
          <span key={`lbl-${idx}`} className="inline-flex items-center gap-1">
            <span className="w-2.5 h-2.5 rounded-full border border-ink/15 dark:border-white/20" style={{ backgroundColor: c.hex }} />
            <span className="font-mono">{c.hex}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
