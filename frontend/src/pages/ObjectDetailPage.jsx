import { useEffect, useState } from "react";
import { ArrowLeft, CheckCircle2, AlertTriangle, X, MapPin, HeartHandshake } from "lucide-react";
import { createClaim, fetchMatches, fetchObject, getToken, updateObjectBbox } from "../api/client";
import EvidenceViewer from "../components/EvidenceViewer";
import BBoxEditor from "../components/BBoxEditor";
import ScoreRing from "../components/ScoreRing";
import MatchLines from "../components/MatchLines";
import PaletteBar from "../components/PaletteBar";

/**
 * Match Detail:
 * - Side-by-side EvidenceViewers with shared toggle
 * - Detective Corkboard (MatchLines)
 * - Sentence-style score
 * - One primary button "This looks like mine" opening the verification question
 * - Thank-you note when an item has been returned
 */
export default function ObjectDetailPage({ dark = false, objectId, onBack }) {
  const [obj, setObj] = useState(null);
  const [matches, setMatches] = useState([]);
  const [sharedMode, setSharedMode] = useState("photo");
  const [selectedMatchIdx, setSelectedMatchIdx] = useState(0);
  const [otherObj, setOtherObj] = useState(null);

  const [editingBbox, setEditingBbox] = useState(false);
  const [manualBbox, setManualBbox] = useState(null);

  const [claimSheetOpen, setClaimSheetOpen] = useState(false);
  const [claimAnswer, setClaimAnswer] = useState("");
  const [meetingSpot, setMeetingSpot] = useState("Library front desk");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  async function load() {
    if (!objectId) return;
    try {
      const o = await fetchObject(objectId);
      setObj(o);
      setManualBbox(o.bbox || null);
      const m = await fetchMatches(objectId);
      setMatches(m);
      if (m.length > 0) {
        const otherId = o.type === "lost" ? m[0].found_object_id : m[0].lost_object_id;
        fetchObject(otherId).then(setOtherObj).catch(() => {});
      }
    } catch (e) {
      setErr(e.message);
    }
  }

  useEffect(() => {
    load();
  }, [objectId]);

  const activeMatch = matches[selectedMatchIdx] || null;

  async function handleSaveBbox() {
    if (!manualBbox) return;
    setErr("");
    setMsg("");
    try {
      const res = await updateObjectBbox(objectId, manualBbox);
      setObj(res.object);
      setEditingBbox(false);
      setMsg(`Outline updated. We checked the board again and found ${res.matches_found} similar item(s).`);
      load();
    } catch (e) {
      setErr(e.message);
    }
  }

  async function handleClaimSubmit(e) {
    e.preventDefault();
    if (!activeMatch) return;
    setErr("");
    if (!getToken()) {
      setErr("Please sign in from the Account tab so the finder can reply.");
      return;
    }
    try {
      await createClaim(activeMatch.id, `${claimAnswer} (Suggested pickup: ${meetingSpot})`);
      setClaimSheetOpen(false);
      setClaimAnswer("");
      setMsg("Sent! Contact details stay private until the finder reads your note and accepts.");
    } catch (e) {
      setErr(e.message);
    }
  }

  if (!obj) {
    return (
      <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 text-sm text-ink/70 dark:text-ink-dark/70">
        {err || "Opening item…"}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-xs font-medium text-ink/70 dark:text-ink-dark/70 hover:text-ink dark:hover:text-ink-dark"
        >
          <ArrowLeft className="w-4 h-4" /> Back to board
        </button>

        <div className="flex items-center gap-2">
          {obj.status === "resolved" && (
            <span className="rubber-stamp text-forest border-forest">RETURNED</span>
          )}
          <button
            type="button"
            onClick={() => setEditingBbox((v) => !v)}
            className="px-3 py-1.5 ui-ctrl border border-kraft-line dark:border-[#443b31] text-xs font-medium text-ink/80 dark:text-ink-dark/80 hover:bg-kraft/30"
          >
            {editingBbox ? "Close outline" : "Adjust outline"}
          </button>
        </div>
      </div>

      {/* Thank-you note when returned */}
      {obj.status === "resolved" && (
        <div className="ui-card bg-forest-soft dark:bg-forest/20 border border-forest/30 p-4 flex items-start gap-3 text-sm text-forest">
          <HeartHandshake className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <strong>Thank you for returning this item.</strong>{" "}
            <span className="font-hand text-lg ml-1">One less thing lost on campus.</span>
          </div>
        </div>
      )}

      {msg && (
        <div className="text-xs bg-forest-soft dark:bg-forest/20 border border-forest/30 text-forest px-4 py-3 ui-ctrl flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" /> {msg}
        </div>
      )}
      {err && (
        <div className="text-xs bg-mustard-soft dark:bg-mustard/15 border border-mustard/40 text-ink dark:text-ink-dark px-4 py-3 ui-ctrl flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-mustard shrink-0" /> {err}
        </div>
      )}

      {editingBbox && obj.image_url && (
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-3">
          <BBoxEditor dark={dark} src={obj.image_url} value={manualBbox} autoValue={obj.bbox} onChange={setManualBbox} />
          <button
            type="button"
            onClick={handleSaveBbox}
            className="px-4 py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white text-xs font-semibold"
          >
            Re-check with this outline
          </button>
        </div>
      )}

      {/* Side-by-side EvidenceViewers with shared toggle */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <EvidenceViewer
          title={obj.title}
          photo={obj.image_url}
          mask={obj.mask_url}
          cutout={obj.mask_url}
          keypoints={obj.image_url}
          mode={sharedMode}
          onModeChange={setSharedMode}
        />

        {otherObj ? (
          <EvidenceViewer
            title={`${otherObj.title} · ${otherObj.zone_name || "Campus"}`}
            photo={otherObj.image_url}
            mask={otherObj.mask_url}
            cutout={otherObj.mask_url}
            keypoints={otherObj.image_url}
            mode={sharedMode}
            onModeChange={setSharedMode}
          />
        ) : (
          <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 flex flex-col justify-between space-y-4">
            <div className="space-y-2">
              <h2 className="font-display text-xl font-bold text-ink dark:text-ink-dark">{obj.title}</h2>
              <p className="text-sm text-ink/75 dark:text-ink-dark/75">{obj.description || "No notes added."}</p>
              <p className="font-hand text-xl text-ink/75 dark:text-ink-dark/75">
                {obj.zone_name ? `seen near ${obj.zone_name}` : "seen on campus"} · {obj.event_date}
              </p>
            </div>
            <PaletteBar palette={obj.palette} />
          </div>
        )}
      </div>

      {/* Detective Corkboard + Sentence-first score + "This looks like mine" */}
      {activeMatch && (
        <div className="space-y-5">
          {matches.length > 1 && (
            <div className="flex flex-wrap gap-2">
              {matches.map((m, idx) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => {
                    setSelectedMatchIdx(idx);
                    const otherId = obj.type === "lost" ? m.found_object_id : m.lost_object_id;
                    fetchObject(otherId).then(setOtherObj).catch(() => {});
                  }}
                  className={`px-3 py-1.5 ui-ctrl border text-xs font-medium ${
                    idx === selectedMatchIdx
                      ? "bg-terracotta text-white border-terracotta"
                      : "bg-surface dark:bg-surface-dark text-ink/75 dark:text-ink-dark/75 border-kraft-line dark:border-[#443b31]"
                  }`}
                >
                  Option #{idx + 1} · {Math.round(m.score_percent)}%
                </button>
              ))}
            </div>
          )}

          <MatchLines fallbackImage={activeMatch.debug_image_url} />

          <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-8">
              <ScoreRing
                showBreakdown
                percent={activeMatch.score_percent}
                colorScore={activeMatch.score_color}
                shapeScore={activeMatch.score_shape}
                orbScore={activeMatch.score_orb}
                inliers={activeMatch.score_inliers}
              />
            </div>

            <div className="lg:col-span-4 flex flex-col items-stretch gap-2">
              <button
                type="button"
                onClick={() => setClaimSheetOpen(true)}
                className="w-full py-3 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white font-display font-bold text-sm transition-colors"
              >
                This looks like mine
              </button>
              <p className="text-[11px] text-center text-ink/60 dark:text-ink-dark/60">
                The finder reads your answer first. Contact details stay private until accepted.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Verification Question + Campus Meeting Spot Bottom Sheet */}
      {claimSheetOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Verify ownership"
          onClick={() => setClaimSheetOpen(false)}
          className="fixed inset-0 z-50 bg-ink/60 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4"
        >
          <form
            onClick={(e) => e.stopPropagation()}
            onSubmit={handleClaimSubmit}
            className="bg-surface dark:bg-surface-dark border-t sm:border border-kraft-line dark:border-[#443b31] rounded-t-[12px] sm:ui-card w-full max-w-lg p-6 space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="font-display text-lg font-bold text-ink dark:text-ink-dark">
                Confirm a small detail
              </h3>
              <button
                type="button"
                aria-label="Close"
                onClick={() => setClaimSheetOpen(false)}
                className="p-1 ui-ctrl text-ink/50 hover:text-ink dark:hover:text-ink-dark"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-ink/75 dark:text-ink-dark/75">
              {otherObj?.verification_question ||
                "Tell the finder one detail only you would know (what's inside, a scratch, a sticker, or a keychain)."}
            </p>

            <textarea
              required
              rows={3}
              value={claimAnswer}
              onChange={(e) => setClaimAnswer(e.target.value)}
              placeholder="Write your note to the finder…"
              className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark focus:outline-none focus:border-terracotta"
            />

            <div className="space-y-1">
              <label className="text-xs font-medium text-ink/75 dark:text-ink-dark/75 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-terracotta" />
                Pick a meeting spot on campus
              </label>
              <select
                value={meetingSpot}
                onChange={(e) => setMeetingSpot(e.target.value)}
                className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark"
              >
                <option>Library front desk</option>
                <option>Main hall reception</option>
                <option>Cafeteria entrance</option>
                <option>Student services office</option>
              </select>
            </div>

            <button
              type="submit"
              className="w-full py-2.5 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white text-sm font-semibold"
            >
              Send note to finder
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
