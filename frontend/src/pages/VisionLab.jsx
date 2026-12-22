import { useState } from "react";
import { Upload, GitCompare, AlertTriangle, CheckCircle2, Wrench } from "lucide-react";
import { labCompare, labSegment } from "../api/client";
import StepStrip from "../components/StepStrip";
import EvidenceViewer from "../components/EvidenceViewer";
import ScoreRing from "../components/ScoreRing";
import MatchLines from "../components/MatchLines";
import PaletteBar from "../components/PaletteBar";

import { METHODS } from "../segmentationMethods";

/**
 * L'Établi (Vision Lab) — page de démonstration pour l'enseignante.
 * Fond kraft chaleureux avec toutes les étapes visibles : bandeau, curseurs,
 * histogramme avant/après découpe et tableau d'indices.
 */
export default function VisionLab() {
  const [fileA, setFileA] = useState(null);
  const [fileB, setFileB] = useState(null);
  const [method, setMethod] = useState("AUTO");
  const [blurKsize, setBlurKsize] = useState(5);
  const [morphKernel, setMorphKernel] = useState(15);
  const [manualOtsu, setManualOtsu] = useState(0);
  const [whiteBalance, setWhiteBalance] = useState(true);
  const [gtBbox, setGtBbox] = useState("");
  const [histMode, setHistMode] = useState("mask");
  const [clickPoint, setClickPoint] = useState(null);

  const [segResult, setSegResult] = useState(null);
  const [cmpResult, setCmpResult] = useState(null);
  const [loadingSeg, setLoadingSeg] = useState(false);
  const [loadingCmp, setLoadingCmp] = useState(false);
  const [error, setError] = useState("");
  const busy = loadingSeg || loadingCmp;
  const methodLabel = METHODS.find((m) => m.id === method).label;

  async function runSegmentation(selectedFile, nextMethod, nextClick, balance = whiteBalance) {
    if (!selectedFile) return;
    setError("");
    setLoadingSeg(true);
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("method", nextMethod);
      fd.append("blur_ksize", String(blurKsize));
      fd.append("morph_kernel", String(morphKernel));
      fd.append("white_balance", String(balance));
      if (manualOtsu > 0) fd.append("otsu_threshold", String(manualOtsu));
      if (gtBbox.trim()) fd.append("gt_bbox", gtBbox.trim());
      if (nextClick) {
        fd.append("click_x", String(nextClick.x));
        fd.append("click_y", String(nextClick.y));
      }
      const data = await labSegment(fd);
      setSegResult(data);
    } catch (err) {
      setSegResult(null);
      setError(err.message);
    } finally {
      setLoadingSeg(false);
    }
  }

  async function runComparison(nextMethod, balance) {
    if (!fileA || !fileB) {
      setError("Déposez deux photos (Photo A et Photo B) pour les épingler côte à côte.");
      return;
    }
    setError("");
    setCmpResult(null);
    setLoadingCmp(true);
    try {
      const fd = new FormData();
      fd.append("file_a", fileA);
      fd.append("file_b", fileB);
      fd.append("method", nextMethod);
      fd.append("white_balance", String(balance));
      const data = await labCompare(fd);
      setCmpResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingCmp(false);
    }
  }

  // The comparison endpoint shares only the method and white balance with the preview.
  function updateAnalysis(nextMethod, nextClick, balance = whiteBalance) {
    if (busy) return;
    setMethod(nextMethod);
    setClickPoint(nextClick);
    setWhiteBalance(balance);
    runSegmentation(fileA, nextMethod, nextClick, balance);
    if (cmpResult && (nextMethod !== method || balance !== whiteBalance)) {
      runComparison(nextMethod, balance);
    }
  }

  const blurThresh = segResult?.quality?.blur_threshold ?? 80;

  return (
    <div className="space-y-6">
      {/* En-tête de l'Établi */}
      <div className="ui-card bg-kraft/60 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-hand text-xl text-terracotta leading-none">Dans les coulisses</p>
          <h1 className="font-display text-2xl font-bold text-ink dark:text-ink-dark flex items-center gap-2 mt-1">
            <Wrench className="w-5 h-5 text-terracotta" />
            L&apos;Établi (Vision Lab)
          </h1>
          <p className="text-sm text-ink/75 dark:text-ink-dark/75 mt-0.5">
            Chaque étape du traitement d&apos;image posée sur l&apos;établi : segmentation, découpe, histogramme et appariement.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex items-center gap-2 px-3.5 py-2 ui-ctrl border border-kraft-line dark:border-[#443b31] bg-surface dark:bg-surface-dark hover:border-terracotta text-xs font-medium cursor-pointer transition-colors">
            <Upload className="w-3.5 h-3.5 text-terracotta" />
            <span className="truncate max-w-[140px]">{fileA ? fileA.name : "Photo A"}</span>
            <input
              type="file"
              disabled={busy}
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) {
                  setFileA(f);
                  setCmpResult(null);
                  setClickPoint(null);
                  runSegmentation(f, method, null);
                }
              }}
            />
          </label>

          <label className="inline-flex items-center gap-2 px-3.5 py-2 ui-ctrl border border-kraft-line dark:border-[#443b31] bg-surface dark:bg-surface-dark hover:border-terracotta text-xs font-medium cursor-pointer transition-colors">
            <GitCompare className="w-3.5 h-3.5 text-forest" />
            <span className="truncate max-w-[140px]">{fileB ? fileB.name : "Photo B (comparer)"}</span>
            <input
              type="file"
              disabled={loadingCmp}
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                setFileB(e.target.files?.[0] || null);
                setCmpResult(null);
              }}
            />
          </label>

          <button
            type="button"
            onClick={() => runComparison(method, whiteBalance)}
            disabled={!fileA || !fileB || busy}
            className="px-4 py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover disabled:opacity-40 text-white text-xs font-semibold transition-colors"
          >
            {loadingCmp ? "Appariement…" : "Comparer A ↔ B"}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-mustard-soft dark:bg-mustard/15 border border-mustard/40 text-ink dark:text-ink-dark text-xs px-4 py-2.5 ui-ctrl flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-mustard shrink-0" />
          {error}
        </div>
      )}

      {/* Bandeau d'étapes */}
      {segResult && (
        <section aria-label="Bandeau des étapes">
          <div className="flex items-center justify-between mb-2">
            <h2 className="font-hand text-xl text-ink/80 dark:text-ink-dark/80">
              1. Bandeau des étapes (cliquez pour agrandir)
            </h2>
            <span className="text-[11px] font-mono text-ink/60 dark:text-ink-dark/60">{segResult.elapsed_ms} ms</span>
          </div>
          <StepStrip steps={segResult.steps} />
        </section>
      )}

      {/* Établi principal : Visionneuse (gauche) + Réglages & Histogramme (droite) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-8 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-3">
            <div role="radiogroup" aria-label="Méthode de segmentation" className="inline-flex flex-wrap gap-1 bg-kraft/40 dark:bg-kraft-dark p-1 ui-ctrl border border-kraft-line/70 dark:border-[#443b31]">
              {METHODS.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  role="radio"
                  aria-checked={method === m.id}
                  disabled={busy}
                  onClick={() => updateAnalysis(m.id, null)}
                  className={`px-3 py-1.5 ui-ctrl text-xs font-medium transition-colors ${
                    method === m.id
                      ? "bg-terracotta text-white"
                      : "text-ink/70 dark:text-ink-dark/70 hover:text-ink dark:hover:text-ink-dark"
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2">
              {clickPoint && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => updateAnalysis(method, null)}
                  className="px-2.5 py-1 ui-ctrl border border-kraft-line dark:border-[#443b31] text-xs font-medium text-terracotta hover:bg-kraft/30"
                >
                  Effacer le clic ({clickPoint.x}, {clickPoint.y})
                </button>
              )}
              {segResult?.iou !== null && segResult?.iou !== undefined && (
                <span className="rubber-stamp text-forest border-forest">
                  IoU {segResult.iou.toFixed(3)}
                </span>
              )}
            </div>
          </div>

          {segResult ? (
            <div className="space-y-3">
              {segResult.status === "NEEDS_TAP" && (
                <div className="bg-mustard-soft dark:bg-mustard/15 border border-mustard/40 text-ink dark:text-ink-dark text-xs px-4 py-2.5 ui-ctrl flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-mustard shrink-0" />
                  <span>Nous n&apos;avons pas trouvé l&apos;objet : touchez-le sur la photo ci-dessous.</span>
                </div>
              )}

              <EvidenceViewer
                title={`${segResult.method} · ${segResult.features.orb_count} points clés`}
                photo={segResult.layers?.photo}
                mask={segResult.layers?.mask}
                cutout={segResult.layers?.cutout}
                keypoints={segResult.layers?.keypoints}
                summary={`Objet localisé par ${segResult.method}`}
                imageSize={segResult.image_size}
                clickPoint={clickPoint}
                onImageClick={method === "AUTO" ? (x, y) => updateAnalysis(method, { x, y }) : null}
              />

              {segResult.candidates?.ranking?.length > 0 && (
                <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-3 flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-semibold text-ink/70 dark:text-ink-dark/70 mr-1">Candidats :</span>
                  {segResult.candidates.ranking.map((c) => (
                    <span
                      key={c.name}
                      className={`px-2 py-0.5 ui-ctrl border font-mono text-[11px] ${
                        c.winner
                          ? "bg-forest-soft dark:bg-forest/20 text-forest border-forest/40 font-semibold"
                          : "bg-paper dark:bg-paper-dark text-ink/70 dark:text-ink-dark/70 border-kraft-line dark:border-[#443b31]"
                      }`}
                    >
                      {c.name} {c.score >= 0 ? c.score.toFixed(2) : "×"}
                      {c.from_tap ? " (votre clic)" : ""}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="ui-card bg-kraft/35 dark:bg-kraft-dark/40 border border-dashed border-kraft-line dark:border-[#443b31] h-80 flex flex-col items-center justify-center text-center p-6">
              <Wrench className="w-8 h-8 text-terracotta mb-3" />
              <p className="font-display font-semibold text-base text-ink dark:text-ink-dark">
                Déposez la Photo A sur l&apos;établi pour inspecter chaque étape
              </p>
              <p className="text-xs text-ink/65 dark:text-ink-dark/65 mt-1">
                Des exemples sont prêts dans <code className="text-terracotta">evaluation/dataset/</code>
              </p>
            </div>
          )}
        </div>

        {/* Panneau droit : Curseurs + Histogramme avant/après */}
        <aside className="lg:col-span-4 space-y-4">
          <div className="ui-card bg-kraft/55 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] p-4 space-y-4">
            <h2 className="font-display text-sm font-bold text-ink dark:text-ink-dark">
              Réglages
            </h2>

            <label className="flex items-center gap-2 text-xs">
              <input
                type="checkbox"
                checked={whiteBalance}
                disabled={busy}
                onChange={(e) => updateAnalysis(method, clickPoint, e.target.checked)}
                className="accent-[#B4472A]"
              />
              Balance des blancs (gray-world)
            </label>

            <p className="border-t border-kraft-line/70 dark:border-[#443b31] pt-3 text-xs text-ink/75 dark:text-ink-dark/75">
              Le clic en mode Auto et les réglages ci-dessous modifient uniquement l’aperçu de la photo A.
            </p>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span>Noyau de flou</span>
                <span className="font-mono text-terracotta font-semibold">{blurKsize} px</span>
              </div>
              <input
                type="range"
                min={3}
                max={15}
                step={2}
                value={blurKsize}
                onChange={(e) => setBlurKsize(Number(e.target.value))}
                className="w-full accent-[#B4472A]"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span>Seuil Otsu (0 = auto)</span>
                <span className="font-mono text-terracotta font-semibold">{manualOtsu === 0 ? "AUTO" : manualOtsu}</span>
              </div>
              <input
                type="range"
                min={0}
                max={250}
                step={1}
                value={manualOtsu}
                onChange={(e) => setManualOtsu(Number(e.target.value))}
                className="w-full accent-[#B4472A]"
              />
            </div>

            <div className="space-y-1">
              <div className="flex justify-between text-xs">
                <span>Taille morphologique</span>
                <span className="font-mono text-terracotta font-semibold">{morphKernel} px</span>
              </div>
              <input
                type="range"
                min={3}
                max={31}
                step={2}
                value={morphKernel}
                onChange={(e) => setMorphKernel(Number(e.target.value))}
                className="w-full accent-[#B4472A]"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-xs">Boîte de référence (IoU)</label>
              <input
                type="text"
                placeholder="[x, y, w, h]"
                value={gtBbox}
                onChange={(e) => setGtBbox(e.target.value)}
                className="w-full bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-1.5 text-xs font-mono focus:outline-none focus:border-terracotta"
              />
            </div>

            <button
              type="button"
              disabled={!fileA || busy}
              onClick={() => runSegmentation(fileA, method, clickPoint)}
              className="w-full py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover disabled:opacity-40 text-white text-xs font-semibold transition-colors"
            >
              {loadingSeg ? "Calcul…" : "Appliquer à l’aperçu"}
            </button>
          </div>

          {segResult && (
            <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-display text-sm font-bold text-ink dark:text-ink-dark">
                  Histogramme couleur
                </h2>
                <div className="inline-flex p-0.5 bg-kraft/50 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] ui-ctrl text-[10px]">
                  <button
                    type="button"
                    onClick={() => setHistMode("mask")}
                    className={`px-2 py-1 ui-ctrl font-medium ${
                      histMode === "mask" ? "bg-forest text-white" : "text-ink/70 dark:text-ink-dark/70"
                    }`}
                  >
                    Découpe seule
                  </button>
                  <button
                    type="button"
                    onClick={() => setHistMode("all")}
                    className={`px-2 py-1 ui-ctrl font-medium ${
                      histMode === "all" ? "bg-terracotta text-white" : "text-ink/70 dark:text-ink-dark/70"
                    }`}
                  >
                    Photo entière
                  </button>
                </div>
              </div>

              <img
                src={
                  histMode === "mask"
                    ? segResult.charts.hsv_histogram
                    : segResult.charts.hsv_histogram_all || segResult.charts.hsv_histogram
                }
                alt={`Histogramme couleur (${histMode === "mask" ? "découpe seule" : "photo entière"})`}
                className="w-full ui-ctrl border border-kraft-line dark:border-[#443b31]"
              />
              <p className="text-[11px] text-ink/65 dark:text-ink-dark/65">
                Basculez entre <strong>Photo entière</strong> et <strong>Découpe seule</strong> pour voir comment le masque élimine les couleurs du décor.
              </p>

              <div className="pt-2 border-t border-kraft-line/70 dark:border-[#443b31] space-y-2">
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="text-ink/65 dark:text-ink-dark/65">Qualité</span>
                  <span className="inline-flex items-center gap-1 font-medium text-right">
                    {segResult.quality.is_acceptable ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-forest shrink-0" />
                    ) : (
                      <AlertTriangle className="w-3.5 h-3.5 text-mustard shrink-0" />
                    )}
                    <span className={segResult.quality.is_blurry ? "text-mustard" : "text-forest"}>
                      Netteté {segResult.quality.laplacian_variance} (sous {blurThresh} = flou)
                    </span>
                  </span>
                </div>
                <PaletteBar palette={segResult.features.palette} />
              </div>
            </div>
          )}
        </aside>
      </div>

      {/* Tableau d'indices (Detective Corkboard) */}
      {loadingCmp && (
        <p role="status" className="text-sm text-ink/75 dark:text-ink-dark/75">
          Comparaison avec {methodLabel} en cours…
        </p>
      )}
      {cmpResult && (
        <section aria-label="Comparaison des photos" className="space-y-4">
          <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5">
            <p className="mb-2 text-xs text-ink/70 dark:text-ink-dark/70">
              Comparaison A ↔ B · {methodLabel} · Balance des blancs {whiteBalance ? "activée" : "désactivée"}
            </p>
            <ScoreRing
              showBreakdown
              scores={cmpResult.scores}
              contextNote="Dans le labo, le lieu et la date prennent des valeurs neutres par défaut."
              inliers={cmpResult.orb.n_inliers}
              distinctAreas={cmpResult.orb.n_distinct_areas}
            />
            {cmpResult.orb.n_distinct_areas === 0 && (
              <p className="mt-3 text-xs text-ink/80 dark:text-ink-dark/80">
                Vérifiez la photo A dans « Découpe papier ». Si la découpe inclut le fond ou exclut une
                partie de l’objet, changez de méthode pour relancer la comparaison.
              </p>
            )}
          </div>

          <MatchLines overlay={cmpResult.match_overlay} fallbackImage={cmpResult.match_image} />
          <p className="text-sm text-ink/75 dark:text-ink-dark/75">
            Deux exemplaires du même modèle peuvent avoir le même motif. La question de vérification
            permet de confirmer un détail propre à votre objet.
          </p>
        </section>
      )}
    </div>
  );
}
