import { useState } from "react";

/**
 * Detective Corkboard visualization for ORB + RANSAC matches.
 * Two photos are pinned side by side on warm kraft board, connected by
 * red strings for RANSAC INLIERS ONLY (rejected matches are hidden so the board stays readable).
 */
export default function MatchLines({ overlay, fallbackImage }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  if (!overlay || !overlay.img_a || !overlay.img_b) {
    if (!fallbackImage) return null;
    return (
      <div className="ui-card bg-kraft/70 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] p-4">
        <img src={fallbackImage} alt="Matching details connected by lines" className="w-full h-auto ui-ctrl border border-kraft-line" />
      </div>
    );
  }

  const { img_a, img_b, size_a, size_b, lines, n_distinct_areas } = overlay;
  const inliers = lines.filter((l) => l.inlier);
  const distinctCount = n_distinct_areas !== undefined ? n_distinct_areas : inliers.length;
  const gap = 48;
  const pad = 28;
  const totalW = pad * 2 + size_a.w + gap + size_b.w;
  const totalH = pad * 2 + Math.max(size_a.h, size_b.h);
  const hovered = hoveredIdx !== null ? inliers[hoveredIdx] : null;

  return (
    <div className="ui-card bg-kraft/75 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] overflow-hidden">
      <div className="px-4 py-2.5 border-b border-kraft-line dark:border-[#443b31] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-terracotta inline-block" />
          <span className="font-hand text-xl text-ink dark:text-ink-dark leading-none">
            {distinctCount > 0
              ? `${distinctCount} zone${distinctCount > 1 ? "s" : ""} distincte${distinctCount > 1 ? "s" : ""} alignée${distinctCount > 1 ? "s" : ""}`
              : "Aucune zone de détail fiable alignée"}
          </span>
        </div>
        <span className="text-[11px] text-ink/65 dark:text-ink-dark/65">
          Seuls les liens géométriquement cohérents sont affichés (RANSAC 4 DDL)
        </span>
      </div>

      <div className="p-2 sm:p-4">
        <svg
          viewBox={`0 0 ${totalW} ${totalH}`}
          className="w-full h-auto block"
          role="img"
          aria-label={`${inliers.length} matching details connected by red strings between the two photos`}
        >
          {/* Left photo with subtle paper frame */}
          <rect
            x={pad - 8}
            y={pad - 8}
            width={size_a.w + 16}
            height={size_a.h + 16}
            fill="#FFFDF9"
            stroke="#D4C2A6"
            strokeWidth="1.5"
          />
          <image href={img_a} x={pad} y={pad} width={size_a.w} height={size_a.h} />
          {/* Top brass/terracotta pin */}
          <circle cx={pad + size_a.w / 2} cy={pad - 4} r="7" fill="#B4472A" stroke="#FFFDF9" strokeWidth="2" />

          {/* Right photo with subtle paper frame */}
          <rect
            x={pad + size_a.w + gap - 8}
            y={pad - 8}
            width={size_b.w + 16}
            height={size_b.h + 16}
            fill="#FFFDF9"
            stroke="#D4C2A6"
            strokeWidth="1.5"
          />
          <image href={img_b} x={pad + size_a.w + gap} y={pad} width={size_b.w} height={size_b.h} />
          <circle cx={pad + size_a.w + gap + size_b.w / 2} cy={pad - 4} r="7" fill="#B4472A" stroke="#FFFDF9" strokeWidth="2" />

          {/* Red strings connecting inliers only */}
          {inliers.map((line, idx) => {
            const isHovered = hoveredIdx === idx;
            const x1 = pad + line.ax;
            const y1 = pad + line.ay;
            const x2 = pad + size_a.w + gap + line.bx;
            const y2 = pad + line.by;
            const opacity = hoveredIdx === null ? 0.85 : isHovered ? 1 : 0.2;

            return (
              <g
                key={idx}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                onClick={() => setHoveredIdx(isHovered ? null : idx)}
                className="cursor-pointer"
              >
                <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth={16} />
                <line
                  x1={x1}
                  y1={y1}
                  x2={x2}
                  y2={y2}
                  stroke="#B4472A"
                  strokeOpacity={opacity}
                  strokeWidth={isHovered ? 3.5 : 2}
                  className="cork-string"
                />
                <circle cx={x1} cy={y1} r={isHovered ? 6.5 : 4.5} fill="#B4472A" stroke="#FFFDF9" strokeWidth="1.5" opacity={opacity} />
                <circle cx={x2} cy={y2} r={isHovered ? 6.5 : 4.5} fill="#B4472A" stroke="#FFFDF9" strokeWidth="1.5" opacity={opacity} />
              </g>
            );
          })}
        </svg>

        {hovered && (
          <div className="mt-2 text-xs text-ink/75 dark:text-ink-dark/75 font-mono">
            Pinned detail #{hoveredIdx + 1} · Hamming distance {hovered.distance}
          </div>
        )}
      </div>
    </div>
  );
}
