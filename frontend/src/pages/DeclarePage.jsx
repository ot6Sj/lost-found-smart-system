import { useEffect, useState } from "react";
import { Upload, ShieldAlert, CheckCircle2, AlertTriangle, ArrowRight, ArrowLeft } from "lucide-react";
import { analyzeImagePreview, createObject, fetchMeta, getToken } from "../api/client";
import BBoxEditor from "../components/BBoxEditor";
import PaletteBar from "../components/PaletteBar";

const STAGES = [
  "Cleaning up the photo",
  "Cutting the object from the background",
  "Noting its main colors",
  "Checking the board for similar items",
];

export default function DeclarePage({ dark = false, onCreated }) {
  const [step, setStep] = useState(1);
  const [meta, setMeta] = useState({ categories: [], zones: [] });
  const [type, setType] = useState("lost");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categorySlug, setCategorySlug] = useState("sac_a_dos");
  const [zoneSlug, setZoneSlug] = useState("bibliotheque");
  const [eventDate, setEventDate] = useState(new Date().toISOString().slice(0, 10));
  const [question, setQuestion] = useState("");

  const [file, setFile] = useState(null);
  const [fileUrl, setFileUrl] = useState("");
  const [autoBbox, setAutoBbox] = useState(null);
  const [manualBbox, setManualBbox] = useState(null);
  const [preview, setPreview] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);

  const [stageIdx, setStageIdx] = useState(-1);
  const [submitting, setSubmitting] = useState(false);
  const [resultMsg, setResultMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetchMeta()
      .then((d) => {
        setMeta(d);
        if (d.categories?.length) setCategorySlug(d.categories[0].slug);
        if (d.zones?.length) setZoneSlug(d.zones[0].slug);
      })
      .catch(() => {});
  }, []);

  async function handleFileSelect(e) {
    const f = e.target.files?.[0];
    if (!f) return;
    setFile(f);
    setFileUrl(URL.createObjectURL(f));
    setError("");
    setAnalyzing(true);
    try {
      const fd = new FormData();
      fd.append("file", f);
      fd.append("method", "AUTO");
      const data = await analyzeImagePreview(fd);
      setPreview(data);
      setAutoBbox(data.bbox || null);
      setManualBbox(data.bbox || null);
      setStep(2);
    } catch (err) {
      setError("We couldn't read that image file. Want to try another photo?");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleSubmit() {
    setError("");
    if (!getToken()) {
      setError("Please sign in from the Account tab so we know who to notify.");
      return;
    }
    if (!file) {
      setError("Please add a photo first.");
      return;
    }

    setStep(4);
    setSubmitting(true);
    setStageIdx(0);
    const timer = setInterval(() => {
      setStageIdx((i) => (i < STAGES.length - 1 ? i + 1 : i));
    }, 350);

    try {
      const fd = new FormData();
      fd.append("type", type);
      fd.append("title", title || "My item");
      fd.append("description", description);
      fd.append("category_slug", categorySlug);
      fd.append("zone_slug", zoneSlug);
      fd.append("event_date", eventDate);
      if (question.trim()) fd.append("verification_question", question.trim());
      fd.append("method", manualBbox ? "MANUAL" : "AUTO");
      if (manualBbox) fd.append("bbox", JSON.stringify(manualBbox));
      fd.append("file", file);

      const res = await createObject(fd);
      setStageIdx(STAGES.length - 1);
      setResultMsg(
        res.matches_found > 0
          ? `Pinned to the board! We spotted ${res.matches_found} item(s) that might be yours.`
          : "Pinned to the board! We'll keep an eye out and let you know if anything similar turns up."
      );
      if (onCreated) setTimeout(onCreated, 1000);
    } catch (err) {
      setError(err.message);
      setStep(3);
    } finally {
      clearInterval(timer);
      setSubmitting(false);
    }
  }

  const isSharp = preview ? !preview.quality.is_blurry : true;
  const isLit = preview ? !preview.quality.is_too_dark && !preview.quality.is_too_bright : true;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div className="space-y-3">
        <p className="font-hand text-xl text-terracotta leading-none">
          {type === "lost" ? "Lost something?" : "Found something?"}
        </p>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-ink dark:text-ink-dark">
          {type === "lost"
            ? "Tell us what it looks like."
            : "Pin it so its owner can recognize it."}
        </h1>
        <div className="grid grid-cols-4 gap-2">
          {["1. Photo", "2. Paper cutout", "3. Notes", "4. Pinning"].map((label, idx) => {
            const num = idx + 1;
            const active = step === num;
            const done = step > num;
            return (
              <div
                key={label}
                className={`text-xs font-medium px-3 py-2 ui-ctrl border text-center transition-colors ${
                  active
                    ? "bg-terracotta text-white border-terracotta"
                    : done
                    ? "bg-forest-soft dark:bg-forest/20 text-forest border-forest/30"
                    : "bg-surface dark:bg-surface-dark text-ink/60 dark:text-ink-dark/60 border-kraft-line dark:border-[#443b31]"
                }`}
              >
                {label}
              </div>
            );
          })}
        </div>
      </div>

      {/* Privacy tip */}
      <div className="bg-mustard-soft dark:bg-mustard/15 border border-mustard/35 ui-card px-4 py-3 flex items-start gap-3 text-xs text-ink dark:text-ink-dark">
        <ShieldAlert className="w-4 h-4 text-mustard shrink-0 mt-0.5" />
        <div>
          <strong>Quick privacy note:</strong> please don&apos;t photograph IDs, student numbers, or bank cards. Cover personal details first.
        </div>
      </div>

      {error && (
        <div className="bg-mustard-soft dark:bg-mustard/15 border border-mustard/40 text-ink dark:text-ink-dark text-xs px-4 py-3 ui-ctrl flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-mustard shrink-0" />
          {error}
        </div>
      )}

      {/* Step 1: Framing guide */}
      {step === 1 && (
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 space-y-5">
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setType("lost")}
              className={`py-2.5 ui-ctrl border text-sm font-semibold transition-colors ${
                type === "lost"
                  ? "bg-mustard-soft dark:bg-mustard/20 border-mustard text-mustard"
                  : "bg-paper dark:bg-paper-dark border-kraft-line dark:border-[#443b31] text-ink/70 dark:text-ink-dark/70"
              }`}
            >
              I lost this
            </button>
            <button
              type="button"
              onClick={() => setType("found")}
              className={`py-2.5 ui-ctrl border text-sm font-semibold transition-colors ${
                type === "found"
                  ? "bg-forest-soft dark:bg-forest/20 border-forest text-forest"
                  : "bg-paper dark:bg-paper-dark border-kraft-line dark:border-[#443b31] text-ink/70 dark:text-ink-dark/70"
              }`}
            >
              I found this
            </button>
          </div>

          <label className="relative flex flex-col items-center justify-center border-2 border-dashed border-kraft-line dark:border-[#443b31] hover:border-terracotta ui-card p-10 cursor-pointer bg-paper dark:bg-paper-dark transition-colors">
            <div className="w-52 h-32 border-2 border-dashed border-terracotta/60 ui-card flex flex-col items-center justify-center mb-3 bg-surface/90 dark:bg-surface-dark">
              <Upload className="w-6 h-6 text-terracotta mb-1.5" />
              <span className="font-hand text-base text-ink/75 dark:text-ink-dark/75 px-3 text-center">
                Center the item on a plain table
              </span>
            </div>
            <span className="font-display text-sm font-semibold text-ink dark:text-ink-dark">
              {analyzing ? "Looking at your photo…" : "Choose or take a photo"}
            </span>
            <span className="text-xs text-ink/60 dark:text-ink-dark/60 mt-1">
              We&apos;ll check if it&apos;s sharp and cut out the object
            </span>
            <input type="file" accept="image/*" capture="environment" className="hidden" onChange={handleFileSelect} />
          </label>
        </div>
      )}

      {/* Step 2: Paper cutout moment + "Is this your bag?" */}
      {step === 2 && preview && (
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display text-lg font-bold text-ink dark:text-ink-dark">
                Is this your object?
              </h2>
              <p className="text-xs text-ink/70 dark:text-ink-dark/70">
                We lifted it off the background. Drag the outline if we missed a strap or corner.
              </p>
            </div>
          </div>

          {/* Kind blur / light feedback */}
          {(!isSharp || !isLit) && (
            <div className="bg-mustard-soft dark:bg-mustard/15 border border-mustard/35 ui-ctrl px-3.5 py-2.5 text-xs text-ink dark:text-ink-dark flex items-center justify-between gap-2">
              <span>
                {!isSharp
                  ? "That photo is a little blurry. Want to try again, or keep going?"
                  : "The lighting looks a bit dim. Want to try a brighter spot?"}
              </span>
              <button type="button" onClick={() => setStep(1)} className="font-semibold text-terracotta hover:underline shrink-0">
                Retake
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
            <BBoxEditor
              dark={dark}
              src={fileUrl}
              value={manualBbox}
              autoValue={autoBbox}
              onChange={setManualBbox}
              onResetAuto={() => setManualBbox(autoBbox)}
              label="Drag to adjust the outline"
            />

            <div className="ui-card bg-kraft/50 dark:bg-kraft-dark border border-kraft-line dark:border-[#443b31] p-4 flex flex-col items-center justify-center space-y-2">
              <span className="font-hand text-lg text-ink/80 dark:text-ink-dark/80 self-start">
                Paper cutout
              </span>
              <img
                src={preview.preview_cutout}
                alt="Object lifted from background"
                className="max-h-56 w-auto object-contain paper-cutout"
              />
            </div>
          </div>

          <div className="pt-2 border-t border-kraft-line/70 dark:border-[#443b31] space-y-2">
            <div className="text-xs font-medium text-ink/70 dark:text-ink-dark/70">Colors we noticed</div>
            <PaletteBar palette={preview.palette} />
          </div>

          <div className="flex justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="inline-flex items-center gap-1.5 px-4 py-2 ui-ctrl border border-kraft-line dark:border-[#443b31] text-sm font-medium text-ink/80 dark:text-ink-dark/80 hover:bg-kraft/30"
            >
              <ArrowLeft className="w-4 h-4" /> Back
            </button>
            <button
              type="button"
              onClick={() => setStep(3)}
              className="inline-flex items-center gap-1.5 px-5 py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white text-sm font-semibold"
            >
              Yes, that&apos;s it <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Notes & where/when */}
      {step === 3 && (
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 space-y-4">
          <h2 className="font-display text-lg font-bold text-ink dark:text-ink-dark">A few quick notes</h2>

          <input
            type="text"
            required
            placeholder="What is it? (e.g. Navy canvas backpack)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark focus:outline-none focus:border-terracotta"
          />

          <textarea
            rows={3}
            placeholder="Any little details? Stickers, a broken zipper, a keychain…"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark focus:outline-none focus:border-terracotta"
          />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark"
            >
              {meta.categories.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name}
                </option>
              ))}
            </select>

            <select
              value={zoneSlug}
              onChange={(e) => setZoneSlug(e.target.value)}
              className="border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark"
            >
              {meta.zones.map((z) => (
                <option key={z.slug} value={z.slug}>
                  {z.name}
                </option>
              ))}
            </select>

            <input
              type="date"
              value={eventDate}
              onChange={(e) => setEventDate(e.target.value)}
              className="border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark"
            />
          </div>

          {type === "found" && (
            <input
              type="text"
              placeholder="Question for the owner (e.g. What's inside the front pocket?)"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="w-full bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-ctrl px-3 py-2 text-sm text-ink dark:text-ink-dark focus:outline-none focus:border-terracotta"
            />
          )}

          <div className="flex justify-between pt-2">
            <button
              type="button"
              onClick={() => setStep(2)}
              className="inline-flex items-center gap-1.5 px-4 py-2 ui-ctrl border border-kraft-line dark:border-[#443b31] text-sm font-medium text-ink/80 dark:text-ink-dark/80"
            >
              <ArrowLeft className="w-4 h-4" /> Back
            </button>
            <button
              type="button"
              onClick={handleSubmit}
              className="px-5 py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white text-sm font-semibold"
            >
              Pin to board
            </button>
          </div>
        </div>
      )}

      {/* Step 4: Honest staged progress */}
      {step === 4 && (
        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-6 space-y-4">
          <h2 className="font-display text-lg font-bold text-ink dark:text-ink-dark">
            {submitting ? "Checking the board…" : "All set"}
          </h2>

          <div className="space-y-2.5">
            {STAGES.map((label, idx) => {
              const done = idx < stageIdx || (!submitting && resultMsg);
              const active = idx === stageIdx && submitting;
              return (
                <div
                  key={label}
                  className={`flex items-center gap-3 px-3.5 py-2.5 ui-ctrl border text-sm transition-colors ${
                    done
                      ? "bg-forest-soft dark:bg-forest/20 border-forest/30 text-forest font-medium"
                      : active
                      ? "bg-terracotta-soft dark:bg-terracotta/15 border-terracotta/40 text-terracotta font-semibold"
                      : "bg-paper dark:bg-paper-dark border-kraft-line dark:border-[#443b31] text-ink/45 dark:text-ink-dark/45"
                  }`}
                >
                  <CheckCircle2 className={`w-4 h-4 shrink-0 ${done ? "text-forest" : active ? "text-terracotta" : "text-ink/30"}`} />
                  {label}
                </div>
              );
            })}
          </div>

          {resultMsg && (
            <div className="text-sm font-medium text-forest bg-forest-soft dark:bg-forest/20 border border-forest/30 ui-ctrl px-4 py-3">
              {resultMsg}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
