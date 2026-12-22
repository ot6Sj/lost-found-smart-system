import { useState } from "react";

// Match the source-image grid used by match_orb_ransac.
const CELL_SIZE = 16;
const MAX_LINKS = 12;

function representativeLinks(lines) {
  const byCell = new Map();
  for (const line of lines) {
    if (!line.inlier) continue;
    const cell = `${Math.floor(line.ax / CELL_SIZE)},${Math.floor(line.ay / CELL_SIZE)}`;
    const best = byCell.get(cell);
    if (!best || line.distance < best.distance) byCell.set(cell, line);
  }

  return [...byCell.values()];
}

function sampleLinks(links) {
  if (links.length <= MAX_LINKS) return links;

  // Different cells can still produce nearly coincident strings.
  const midpoint = (line) => (line.ay + line.by) / 2;
  const spaced = [];
  for (const link of links.sort((a, b) => midpoint(a) - midpoint(b))) {
    if (!spaced.length || midpoint(link) - midpoint(spaced.at(-1)) >= 5) {
      spaced.push(link);
    }
  }
  if (spaced.length <= MAX_LINKS) return spaced;
  const step = (spaced.length - 1) / (MAX_LINKS - 1);
  return Array.from({ length: MAX_LINKS }, (_, i) => spaced[Math.round(i * step)]);
}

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
  const representatives = representativeLinks(lines);
  const distinctCount = n_distinct_areas ?? representatives.length;
  const links = sampleLinks(representatives);
  const gap = 48;
  const pad = 28;
  const totalW = pad * 2 + size_a.w + gap + size_b.w;
  const totalH = pad * 2 + Math.max(size_a.h, size_b.h);
  const hovered = hoveredIdx !== null ? links[hoveredIdx] : null;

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
          {links.length > 0 && `${links.length} liens affichés · `}RANSAC à 4 degrés de liberté
        </span>
      </div>

      <div className="p-2 sm:p-4">
        <svg
          viewBox={`0 0 ${totalW} ${totalH}`}
          className="w-full h-auto block"
          role="img"
          aria-label={`${links.length} liens affichés pour ${distinctCount} zones alignées entre les deux photos`}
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
          {links.map((line, idx) => {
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
            Lien nº {hoveredIdx + 1} · Distance entre descripteurs {hovered.distance}
          </div>
        )}
      </div>
    </div>
  );
}
