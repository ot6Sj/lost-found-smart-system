import { useRef, useState } from "react";
import { Crosshair } from "lucide-react";

const MODES = [
  { id: "photo", label: "Photo" },
  { id: "cutout", label: "Découpe papier" },
  { id: "mask", label: "Contour" },
  { id: "keypoints", label: "Détails" },
];

/**
 * EvidenceViewer using tactile physical metaphors:
 * Photo · Paper cutout · Outline · Details
 * Supports optional tap-to-lock-on in 800px image coordinates.
 */
export default function EvidenceViewer({
  photo,
  mask,
  cutout,
  keypoints,
  title = "Object view",
  summary = "",
  mode: controlledMode,
  onModeChange,
  compact = false,
  imageSize = null,
  onImageClick = null,
  clickPoint = null,
}) {
  const [localMode, setLocalMode] = useState("photo");
  const imgRef = useRef(null);
  const mode = controlledMode ?? localMode;
  const setMode = onModeChange ?? setLocalMode;

  const sources = {
    photo,
    cutout: cutout || mask || photo,
    mask: mask || photo,
    keypoints: keypoints || cutout || photo,
  };

  const available = {
    photo: Boolean(photo),
    cutout: Boolean(cutout || mask),
    mask: Boolean(mask),
    keypoints: Boolean(keypoints),
  };

  function handleImgClick(e) {
    if (!onImageClick || !imgRef.current || !imageSize) return;
    const r = imgRef.current.getBoundingClientRect();
    const x = Math.round(((e.clientX - r.left) * imageSize.width) / Math.max(1, r.width));
    const y = Math.round(((e.clientY - r.top) * imageSize.height) / Math.max(1, r.height));
    onImageClick(
      Math.max(0, Math.min(imageSize.width - 1, x)),
      Math.max(0, Math.min(imageSize.height - 1, y))
    );
  }

  return (
    <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] relative overflow-hidden flex flex-col">
      <div className="px-3.5 py-2.5 border-b border-kraft-line/80 dark:border-[#443b31] flex flex-wrap items-center justify-between gap-2">
        <span className="font-display font-semibold text-sm text-ink dark:text-ink-dark truncate">{title}</span>
        <div
          role="tablist"
          aria-label={`View modes for ${title}`}
          className="inline-flex p-0.5 bg-kraft/50 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] ui-ctrl text-[11px] font-medium"
        >
          {MODES.map((m) => (
            <button
              key={m.id}
              role="tab"
              type="button"
              aria-selected={mode === m.id}
              disabled={!available[m.id] && m.id !== "photo"}
              onClick={() => setMode(m.id)}
              className={`px-2.5 py-1 ui-ctrl transition-colors duration-150 disabled:opacity-35 ${
                mode === m.id
                  ? "bg-terracotta text-white"
                  : "text-ink/70 dark:text-ink-dark/70 hover:text-ink dark:hover:text-ink-dark"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      <div
        className={`relative overflow-hidden flex items-center justify-center p-4 ${
          compact ? "h-56" : "h-[360px]"
        } ${
          mode === "cutout"
            ? "bg-kraft/40 dark:bg-kraft-dark/60"
            : "bg-paper dark:bg-paper-dark"
        }`}
      >
        {sources[mode] ? (
          <div className="relative inline-flex items-center justify-center max-h-full max-w-full">
            <img
              ref={imgRef}
              src={sources[mode]}
              alt={summary || `${title} — ${mode}`}
              onClick={handleImgClick}
              style={{ maxHeight: compact ? "12.5rem" : "328px", objectFit: "contain" }}
              className={`max-h-full max-w-full object-contain ui-ctrl transition-all duration-200 ${
                onImageClick ? "cursor-crosshair" : ""
              } ${
                mode === "cutout" ? "paper-cutout" : "border border-kraft-line/70 dark:border-[#443b31]"
              }`}
            />
            {clickPoint && imageSize && (
              <span
                aria-hidden="true"
                style={{
                  left: `${(clickPoint.x / imageSize.width) * 100}%`,
                  top: `${(clickPoint.y / imageSize.height) * 100}%`,
                }}
                className="absolute -translate-x-1/2 -translate-y-1/2 w-5 h-5 rounded-full border-2 border-white bg-terracotta/90 pointer-events-none shadow-sm"
              />
            )}
          </div>
        ) : (
          <div className="text-xs text-ink/50 dark:text-ink-dark/50">No photo added</div>
        )}

        {onImageClick && sources[mode] && (
          <span className="inline-flex items-center gap-1 text-[11px] font-medium absolute top-2.5 left-3.5 text-ink/80 dark:text-ink-dark/80 bg-surface/90 dark:bg-surface-dark/90 px-2.5 py-1 ui-ctrl border border-kraft-line/70 dark:border-[#443b31] pointer-events-none">
            <Crosshair className="w-3 h-3 text-terracotta" />
            Touchez l&apos;objet pour le verrouiller
          </span>
        )}

        {mode === "cutout" && (
          <span className="font-hand text-base absolute bottom-2.5 left-3.5 text-ink/80 dark:text-ink-dark/80 bg-surface/85 dark:bg-surface-dark/85 px-2 py-0.5 ui-ctrl border border-kraft-line/70 dark:border-[#443b31]">
            détaché du fond
          </span>
        )}
      </div>
    </div>
  );
}
