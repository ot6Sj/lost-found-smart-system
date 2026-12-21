import { useEffect, useState } from "react";
import { fetchMatches, fetchObjects } from "../api/client";
import PaletteBar from "../components/PaletteBar";
import ScoreRing from "../components/ScoreRing";
import EmptyShelf from "../components/EmptyShelf";

const TILTS = ["-0.7deg", "0.5deg", "-0.4deg", "0.6deg"];

export default function ObjectsPage({ onOpenObject }) {
  const [objects, setObjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [matches, setMatches] = useState([]);
  const [filterType, setFilterType] = useState("");

  useEffect(() => {
    fetchObjects(filterType || undefined).then(setObjects).catch(() => {});
  }, [filterType]);

  async function handleSelect(obj) {
    setSelected(obj);
    try {
      const m = await fetchMatches(obj.id);
      setMatches(m);
    } catch {
      setMatches([]);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-hand text-xl text-terracotta leading-none">Everything pinned</p>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-ink dark:text-ink-dark mt-1">
            Campus board
          </h1>
        </div>

        <div className="inline-flex p-1 bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] ui-ctrl text-xs font-medium">
          {[
            { id: "", label: "All" },
            { id: "lost", label: "Lost" },
            { id: "found", label: "Found" },
          ].map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => setFilterType(f.id)}
              className={`px-3 py-1.5 ui-ctrl transition-colors ${
                filterType === f.id
                  ? "bg-terracotta text-white"
                  : "text-ink/70 dark:text-ink-dark/70 hover:text-ink dark:hover:text-ink-dark"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        <div className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-6">
          {objects.length === 0 ? (
            <div className="col-span-full ui-card bg-kraft/40 dark:bg-kraft-dark/40 border border-kraft-line dark:border-[#443b31]">
              <EmptyShelf
                title="No items on this shelf yet."
                body="Use Pin item to add a lost or found object to the board."
              />
            </div>
          ) : (
            objects.map((obj, idx) => {
              const tilt = TILTS[idx % TILTS.length];
              const isReturned = obj.status === "resolved";
              return (
                <div
                  key={obj.id}
                  onClick={() => handleSelect(obj)}
                  style={{ transform: `rotate(${tilt})` }}
                  className={`polaroid text-left cursor-pointer ${
                    selected?.id === obj.id ? "ring-2 ring-terracotta" : ""
                  }`}
                >
                  <div className="relative bg-paper dark:bg-paper-dark aspect-[4/3] overflow-hidden border border-kraft-line/70 dark:border-[#443b31]">
                    {obj.image_url && (
                      <img src={obj.image_url} alt={obj.title} className="w-full h-full object-cover" />
                    )}
                    <span
                      className={`rubber-stamp absolute top-2.5 right-2.5 bg-surface/90 dark:bg-surface-dark/90 ${
                        isReturned
                          ? "text-forest border-forest"
                          : obj.type === "lost"
                          ? "text-mustard border-mustard"
                          : "text-forest border-forest"
                      }`}
                    >
                      {isReturned ? "RETURNED" : obj.type === "lost" ? "LOST" : "FOUND"}
                    </span>
                  </div>

                  <div className="pt-3 px-1 space-y-2">
                    <div className="font-display font-bold text-base text-ink dark:text-ink-dark truncate">
                      {obj.title}
                    </div>
                    <p className="font-hand text-lg text-ink/75 dark:text-ink-dark/75 leading-tight truncate">
                      {obj.zone_name ? `near ${obj.zone_name}` : "on campus"} · {obj.event_date}
                    </p>
                    <PaletteBar palette={obj.palette} />
                    {onOpenObject && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onOpenObject(obj.id);
                        }}
                        className="text-xs font-semibold text-terracotta hover:underline pt-1"
                      >
                        Open details →
                      </button>
                    )}
                  </div>
                </div>
              );
            })
          )}
        </div>

        <div className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] p-5 space-y-4">
          <h2 className="font-display text-base font-bold text-ink dark:text-ink-dark">
            These might match
          </h2>
          {!selected ? (
            <p className="text-xs text-ink/65 dark:text-ink-dark/65">
              Click any Polaroid on the left to see possible matches.
            </p>
          ) : matches.length === 0 ? (
            <p className="text-xs text-ink/65 dark:text-ink-dark/65">
              Nothing similar on the board yet.
            </p>
          ) : (
            <div className="space-y-4">
              {matches.map((m) => (
                <div
                  key={m.id}
                  className="bg-paper dark:bg-paper-dark border border-kraft-line dark:border-[#443b31] ui-card p-3 space-y-2"
                >
                  <ScoreRing
                    percent={m.score_percent}
                    colorScore={m.score_color}
                    shapeScore={m.score_shape}
                    orbScore={m.score_orb}
                    inliers={m.score_inliers}
                  />
                  {m.debug_image_url && (
                    <img
                      src={m.debug_image_url}
                      alt="Pinned details"
                      className="w-full ui-ctrl border border-kraft-line dark:border-[#443b31]"
                    />
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
