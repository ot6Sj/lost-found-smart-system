import { useState } from "react";
import { HelpCircle } from "lucide-react";

/**
 * Sentence-first resemblance note (French).
 * Percentage stays available in small print with "ressemblance visuelle, pas une certitude".
 */
export default function ScoreRing({
  percent,
  colorScore,
  shapeScore,
  orbScore,
  orbUsed = true,
  inliers = 0,
  distinctAreas,
  summary = "",
  showBreakdown = false,
}) {
  const [infoOpen, setInfoOpen] = useState(false);
  const value = Math.max(0, Math.min(100, Number(percent) || 0));

  const headline =
    value >= 75
      ? "Ressemble beaucoup au vôtre"
      : value >= 55
      ? "Pourrait correspondre"
      : "À vérifier";

  const stamp =
    value >= 75
      ? { text: "Piste forte", cls: "text-forest border-forest" }
      : value >= 55
      ? { text: "À vérifier", cls: "text-terracotta border-terracotta" }
      : { text: "Possible", cls: "text-mustard border-mustard" };

  const areas = distinctAreas !== undefined ? distinctAreas : inliers;
  const notes = [];
  if (colorScore !== undefined && colorScore !== null) {
    if (colorScore >= 0.72) notes.push("Couleurs très proches");
    else if (colorScore >= 0.5) notes.push("Couleurs assez proches");
    else notes.push("Couleurs différentes");
  }
  if (shapeScore !== undefined && shapeScore !== null) {
    if (shapeScore >= 0.72) notes.push("Même forme générale");
    else if (shapeScore >= 0.5) notes.push("Forme comparable");
    else notes.push("Contour différent");
  }
  if (orbUsed && areas > 0) {
    notes.push(`${areas} zone${areas > 1 ? "s" : ""} distincte${areas > 1 ? "s" : ""} alignée${areas > 1 ? "s" : ""}`);
  } else if (orbUsed) {
    notes.push("Peu de détails alignés");
  } else if (colorScore !== undefined) {
    notes.push("Surface unie (peu de texture)");
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <h3 className="font-display text-xl font-bold text-ink dark:text-ink-dark leading-snug">
            {headline}
          </h3>
          {notes.length > 0 ? (
            <p className="text-sm text-ink/75 dark:text-ink-dark/75">
              {notes.join(" · ")}
            </p>
          ) : summary ? (
            <p className="text-sm text-ink/75 dark:text-ink-dark/75">{summary}</p>
          ) : null}
        </div>
        <span className={`rubber-stamp ${stamp.cls}`}>{stamp.text}</span>
      </div>

      <div className="flex flex-wrap items-center gap-3 text-xs text-ink/60 dark:text-ink-dark/60">
        <span>
          Similarité : <strong className="font-mono text-ink dark:text-ink-dark">{Math.round(value)}%</strong> · ressemblance visuelle, pas une certitude
        </span>
        {showBreakdown && (
          <button
            type="button"
            onClick={() => setInfoOpen((v) => !v)}
            className="inline-flex items-center gap-1 text-terracotta hover:underline font-medium"
          >
            <HelpCircle className="w-3.5 h-3.5" />
            Comment c&apos;est calculé ?
          </button>
        )}
      </div>

      {infoOpen && (
        <div className="p-3.5 ui-card bg-kraft/50 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] text-xs leading-relaxed text-ink/85 dark:text-ink-dark/85">
          Nous découpons d&apos;abord l&apos;objet du fond pour ignorer le décor. Nous comparons ensuite ses{" "}
          <strong>couleurs</strong> (35 %), sa <strong>forme</strong> (20 %) et ses <strong>détails locaux</strong>{" "}
          (35 %, zones distinctes alignées par RANSAC 4 DDL), avec un léger poids pour le lieu et la date. Si l&apos;objet est uni, le score s&apos;appuie sur la couleur et la forme.
        </div>
      )}

      {showBreakdown && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
          {[
            { label: "Couleurs", val: colorScore },
            { label: "Forme", val: shapeScore },
            { label: "Détails locaux", val: orbUsed ? orbScore : null },
          ].map((row) => {
            const pct = row.val !== null && row.val !== undefined ? Math.round(row.val * 100) : null;
            return (
              <div
                key={row.label}
                className="p-2.5 ui-ctrl bg-paper dark:bg-paper-dark border border-kraft-line/80 dark:border-[#443b31] space-y-1.5"
              >
                <div className="flex justify-between text-[11px] font-medium">
                  <span className="text-ink/80 dark:text-ink-dark/80">{row.label}</span>
                  <span className="font-mono text-ink/60 dark:text-ink-dark/60">
                    {pct !== null ? `${pct}%` : "Uni"}
                  </span>
                </div>
                <div className="h-1.5 w-full rounded-full bg-kraft dark:bg-[#443b31] overflow-hidden">
                  {pct !== null && (
                    <div
                      className="h-full bg-forest rounded-full transition-all duration-200"
                      style={{ width: `${Math.max(4, pct)}%` }}
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
