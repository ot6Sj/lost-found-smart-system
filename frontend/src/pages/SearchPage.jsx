import { useEffect, useState } from "react";
import { Search, Upload, Bell, AlertTriangle } from "lucide-react";
import { fetchMeta, searchByPhoto } from "../api/client";
import PaletteBar from "../components/PaletteBar";
import ScoreRing from "../components/ScoreRing";
import EmptyShelf from "../components/EmptyShelf";

const TILTS = ["-0.6deg", "0.5deg", "-0.4deg", "0.7deg"];

export default function SearchPage({ onOpenObject }) {
  const [meta, setMeta] = useState({ categories: [] });
  const [file, setFile] = useState(null);
  const [fileUrl, setFileUrl] = useState("");
  const [type, setType] = useState("found");
  const [categorySlug, setCategorySlug] = useState("");
  const [minScore, setMinScore] = useState(40);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);
  const [notifySaved, setNotifySaved] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchMeta().then(setMeta).catch(() => {});
  }, []);

  async function handleSearch(e) {
    e.preventDefault();
    if (!file) {
      setError("Add a photo of what you're looking for first.");
      return;
    }
    setError("");
    setNotifySaved(false);
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      if (type) fd.append("type", type);
      if (categorySlug) fd.append("category_slug", categorySlug);
      fd.append("method", "AUTO");
      const res = await searchByPhoto(fd);
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const filtered = (data?.results || []).filter((r) => r.scores.score_percent >= minScore);

  return (
    <div className="space-y-6">
      <div>
        <p className="font-hand text-xl text-terracotta leading-none">Table view</p>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-ink dark:text-ink-dark mt-1">
          These might be yours
        </h1>
        <p className="text-sm text-ink/70 dark:text-ink-dark/70 mt-0.5">
          Your photo sits on the left. Possible matches are laid out as Polaroids on the right — you decide.
        </p>
      </div>

      {/* Two-pane table view */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Sticky Query Photo */}
        <form
          onSubmit={handleSearch}
          className="lg:col-span-4 lg:sticky lg:top-6 ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-4"
        >
          <label className="block border-2 border-dashed border-kraft-line dark:border-[#443b31] hover:border-terracotta ui-card p-4 cursor-pointer bg-paper dark:bg-paper-dark text-center transition-colors">
            {fileUrl ? (
              <img src={fileUrl} alt="Your item" className="w-full h-44 object-contain ui-ctrl mb-2" />
            ) : (
              <div className="h-36 flex flex-col items-center justify-center">
                <Upload className="w-6 h-6 text-terracotta mb-1.5" />
                <span className="text-xs font-medium text-ink/80 dark:text-ink-dark/80">Drop your photo here</span>
              </div>
            )}
            <span className="text-[11px] text-ink/60 dark:text-ink-dark/60 truncate block">
              {file ? file.name : "Choose a photo to compare"}
            </span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) {
                  setFile(f);
                  setFileUrl(URL.createObjectURL(f));
                }
              }}
            />
          </label>

          <div className="grid grid-cols-2 gap-2">
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="border border-kraft-line dark:border-[#443b31] ui-ctrl px-2.5 py-2 text-xs bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark"
            >
              <option value="found">Look in: Found</option>
              <option value="lost">Look in: Lost</option>
              <option value="">All items</option>
            </select>

            <select
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="border border-kraft-line dark:border-[#443b31] ui-ctrl px-2.5 py-2 text-xs bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark"
            >
              <option value="">All categories</option>
              {meta.categories.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <div className="flex justify-between text-xs">
              <span className="text-ink/70 dark:text-ink-dark/70 font-medium">Show items above</span>
              <span className="font-mono font-semibold text-terracotta">{minScore}%</span>
            </div>
            <input
              type="range"
              min={0}
              max={95}
              step={5}
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-full accent-[#B4472A]"
            />
          </div>

          <button
            type="submit"
            disabled={loading || !file}
            className="w-full inline-flex items-center justify-center gap-2 bg-terracotta hover:bg-terracotta-hover disabled:opacity-40 text-white text-sm font-semibold py-2.5 ui-ctrl transition-colors"
          >
            <Search className="w-4 h-4" />
            {loading ? "Looking through the board…" : "Look for similar items"}
          </button>

          {data?.query_palette && (
            <div className="pt-3 border-t border-kraft-line/70 dark:border-[#443b31] space-y-1.5">
              <div className="text-[11px] font-medium text-ink/65 dark:text-ink-dark/65">Colors in your photo</div>
              <PaletteBar palette={data.query_palette} />
            </div>
          )}

          {error && (
            <div className="text-xs bg-mustard-soft dark:bg-mustard/15 border border-mustard/40 text-ink dark:text-ink-dark p-3 ui-ctrl flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-mustard shrink-0" />
              {error}
            </div>
          )}
        </form>

        {/* Right Polaroid Table */}
        <div className="lg:col-span-8 space-y-4">
          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              {[1, 2].map((k) => (
                <div key={k} className="polaroid space-y-3 skeleton">
                  <div className="h-44 bg-kraft/70 dark:bg-kraft-dark" />
                  <div className="h-4 w-2/3 bg-kraft/70 dark:bg-kraft-dark ui-ctrl" />
                  <div className="h-3 w-1/2 bg-kraft/50 dark:bg-kraft-dark/60 ui-ctrl" />
                </div>
              ))}
            </div>
          ) : !data ? (
            <div className="ui-card bg-kraft/40 dark:bg-kraft-dark/40 border border-kraft-line dark:border-[#443b31]">
              <EmptyShelf
                title="Put a photo on the table to start."
                body="We'll lay out the closest matches here like Polaroids so you can compare them yourself."
              />
            </div>
          ) : filtered.length === 0 ? (
            <div className="ui-card bg-kraft/40 dark:bg-kraft-dark/40 border border-kraft-line dark:border-[#443b31] pb-6 text-center">
              <EmptyShelf
                title={`Nothing above ${minScore}% right now.`}
                body="Try lowering the slider on the left, or leave your note and we'll let you know if something turns up."
              />
              <button
                type="button"
                onClick={() => setNotifySaved(true)}
                className="inline-flex items-center gap-2 px-4 py-2 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white text-xs font-semibold"
              >
                <Bell className="w-3.5 h-3.5" />
                {notifySaved ? "We'll notify you if one appears" : "Notify me"}
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              {filtered.map((r, idx) => {
                const tilt = TILTS[idx % TILTS.length];
                return (
                  <button
                    key={r.object.id}
                    type="button"
                    onClick={() => onOpenObject && onOpenObject(r.object.id)}
                    style={{ transform: `rotate(${tilt})` }}
                    className="polaroid text-left space-y-3 focus:outline-none focus:ring-2 focus:ring-terracotta"
                  >
                    <div className="bg-paper dark:bg-paper-dark aspect-[4/3] overflow-hidden border border-kraft-line/70 dark:border-[#443b31]">
                      {r.object.image_url && (
                        <img
                          src={r.object.image_url}
                          alt={r.object.title}
                          className="w-full h-full object-cover"
                        />
                      )}
                    </div>

                    <div className="space-y-2 px-1">
                      <ScoreRing
                        percent={r.scores.score_percent}
                        colorScore={r.scores.score_color}
                        shapeScore={r.scores.score_shape}
                        orbScore={r.scores.score_orb}
                        orbUsed={r.scores.orb_used}
                        inliers={r.n_inliers}
                      />
                      <div className="font-hand text-lg text-ink/75 dark:text-ink-dark/75 leading-tight">
                        {r.object.title} · {r.object.zone_name || "on campus"}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
