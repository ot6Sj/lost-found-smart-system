import { useState } from "react";
import { HelpCircle } from "lucide-react";

const percentage = new Intl.NumberFormat("fr-FR", { style: "percent", maximumFractionDigits: 2 });

// Saved matches only provide a label code. Live comparisons also provide label_fr.
const presentation = {
  strong: {
    headline: "Ressemble beaucoup au vôtre",
    stamp: "Piste forte",
    cls: "text-forest border-forest",
  },
  medium: {
    headline: "Pourrait correspondre",
    stamp: "À vérifier",
    cls: "text-terracotta border-terracotta",
  },
  weak: {
    headline: "Quelques ressemblances",
    stamp: "Possible",
    cls: "text-mustard border-mustard",
  },
  hidden: { headline: "Faible ressemblance" },
};

/**
 * Sentence-first resemblance note (French).
 * Percentage stays available in small print with "ressemblance visuelle, pas une certitude".
 */
export default function ScoreRing({
  scores,
  inliers = 0,
  distinctAreas,
  showBreakdown = false,
  contextNote,
}) {
  const [infoOpen, setInfoOpen] = useState(false);
  const {
    score_percent: percent,
    score_color: colorScore,
    score_shape: shapeScore,
    score_orb: orbScore,
    orb_used: orbUsed = true,
    weights_used: weights,
    summary,
  } = scores;
  const value = Math.max(0, Math.min(100, Number(percent) || 0));
  const components = [
    { label: "Couleurs", val: colorScore, weight: weights?.color },
    { label: "Forme", val: shapeScore, weight: weights?.shape },
    { label: "Détails locaux", val: orbUsed ? orbScore : null, weight: weights?.orb },
  ];
  if (weights?.cnn != null) {
    components.push({ label: "CNN", val: scores.score_cnn, weight: weights.cnn });
  }

  const display = presentation[scores.label];

  const notes = [];
  if (colorScore !== undefined && colorScore !== null) {
    if (colorScore >= 0.72) notes.push("Couleurs très proches");
    else if (colorScore >= 0.5) notes.push("Couleurs assez proches");
    else notes.push("Couleurs différentes sur les photos");
  }
  if (shapeScore !== undefined && shapeScore !== null) {
    if (shapeScore >= 0.72) notes.push("Même forme générale");
    else if (shapeScore >= 0.5) notes.push("Forme comparable");
    else notes.push("Contour différent");
  }
  if (orbUsed && distinctAreas > 0) {
    notes.push(distinctAreas === 1 ? "1 zone distincte alignée" : `${distinctAreas} zones distinctes alignées`);
  } else if (orbUsed && distinctAreas == null && inliers > 0) {
    notes.push(inliers === 1 ? "1 point aligné" : `${inliers} points alignés`);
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
            {display?.headline ?? "Similarité visuelle"}
          </h3>
          {notes.length > 0 ? (
            <p className="text-sm text-ink/75 dark:text-ink-dark/75">
              {notes.join(" · ")}
            </p>
          ) : summary ? (
            <p className="text-sm text-ink/75 dark:text-ink-dark/75">{summary}</p>
          ) : null}
        </div>
        {display?.stamp && (
          <span className={`rubber-stamp ${display.cls}`}>{scores.label_fr ?? display.stamp}</span>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3 text-xs text-ink/60 dark:text-ink-dark/60">
        <span>
          Similarité : <strong className="font-mono text-ink dark:text-ink-dark">{Math.round(value)}%</strong> · ressemblance visuelle, pas une certitude
        </span>
        {showBreakdown && (
          <button
            type="button"
            aria-expanded={infoOpen}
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
          {weights && (
            <p>
              <strong>Poids dans le score visuel</strong> ·{" "}
              {components.map(({ label, weight }) => `${label} ${percentage.format(weight)}`).join(" · ")}
            </p>
          )}
          <p>Les détails locaux dépendent du nombre de zones distinctes alignées par RANSAC.</p>
          <p>Le score final combine la ressemblance visuelle, le lieu et la date. {contextNote}</p>
          <dl className="mt-2 flex flex-wrap gap-x-5 gap-y-1 font-mono">
            {[
              ["Visuel", scores.score_visual],
              ["Lieu", scores.score_location],
              ["Date", scores.score_date],
              ["Score final", scores.score_total],
            ].map(([label, score]) => score != null && (
              <div key={label} className="flex gap-1">
                <dt>{label}</dt>
                <dd className="font-bold">{percentage.format(score)}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      {showBreakdown && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
          {components.map((row) => {
            const pct = row.val !== null && row.val !== undefined ? Math.round(row.val * 100) : null;
            return (
              <div
                key={row.label}
                className="p-2.5 ui-ctrl bg-paper dark:bg-paper-dark border border-kraft-line/80 dark:border-[#443b31] space-y-1.5"
              >
                <div className="flex justify-between text-[11px] font-medium">
                  <span className="text-ink/80 dark:text-ink-dark/80">{row.label}</span>
                  <span className="font-mono text-ink/60 dark:text-ink-dark/60">
                    {pct !== null ? percentage.format(row.val) : "Uni"}
                  </span>
                </div>
                <div className="h-1.5 w-full rounded-full bg-kraft dark:bg-[#443b31] overflow-hidden">
                  {pct !== null && (
                    <div
                      className="h-full bg-forest rounded-full transition-all duration-200"
                      style={{ width: `${pct}%` }}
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
