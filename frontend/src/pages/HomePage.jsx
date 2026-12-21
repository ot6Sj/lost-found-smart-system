import { useEffect, useState } from "react";
import { fetchObjects } from "../api/client";
import EmptyShelf from "../components/EmptyShelf";

const TILTS = ["-0.8deg", "0.6deg", "-0.4deg", "0.8deg", "-0.6deg", "0.5deg"];

export default function HomePage({ onNavigate, onOpenObject }) {
  const [recentFinds, setRecentFinds] = useState([]);

  useEffect(() => {
    fetchObjects("found")
      .then((list) => setRecentFinds(list.slice(0, 6)))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-10">
      {/* Calm editorial board header */}
      <section className="pt-2 pb-4 border-b border-kraft-line dark:border-[#443b31] flex flex-col lg:flex-row lg:items-end justify-between gap-6">
        <div className="max-w-2xl space-y-3">
          <p className="font-hand text-2xl text-terracotta leading-none">
            Campus Lost &amp; Found Board
          </p>
          <h1 className="font-display text-3xl sm:text-4xl font-bold text-ink dark:text-ink-dark leading-tight">
            Lost something? Let&apos;s help it find its way back.
          </h1>
          <p className="text-sm sm:text-base text-ink/75 dark:text-ink-dark/75 leading-relaxed">
            How it works: snap a photo, we lift the object off its background, and we compare its colors, shape, and small details against items people turned in.
          </p>
        </div>

        <div className="flex flex-wrap gap-3 shrink-0">
          <button
            type="button"
            onClick={() => onNavigate("declare")}
            className="px-6 py-3 ui-ctrl bg-terracotta hover:bg-terracotta-hover text-white font-display font-bold text-sm transition-colors"
          >
            I lost something
          </button>
          <button
            type="button"
            onClick={() => onNavigate("declare")}
            className="px-6 py-3 ui-ctrl bg-forest hover:bg-emerald-800 text-white font-display font-bold text-sm transition-colors"
          >
            I found something
          </button>
        </div>
      </section>

      {/* Pinned Polaroids Board */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-display text-xl font-bold text-ink dark:text-ink-dark">
            Recently pinned on the board
          </h2>
          <button
            type="button"
            onClick={() => onNavigate("search")}
            className="text-xs font-semibold text-terracotta hover:underline"
          >
            Search by photo →
          </button>
        </div>

        {recentFinds.length === 0 ? (
          <div className="ui-card bg-kraft/40 dark:bg-kraft-dark/50 border border-kraft-line dark:border-[#443b31]">
            <EmptyShelf
              title="The board is clear right now."
              body="No found items have been pinned yet. If you spotted something on campus, pin it here so its owner can recognize it."
            />
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-7 pt-2">
            {recentFinds.map((item, idx) => {
              const tilt = TILTS[idx % TILTS.length];
              const isReturned = item.status === "resolved";
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onOpenObject && onOpenObject(item.id)}
                  style={{ transform: `rotate(${tilt})` }}
                  className="polaroid text-left relative group focus:outline-none focus:ring-2 focus:ring-terracotta"
                >
                  {/* String hole / pin */}
                  <span
                    aria-hidden="true"
                    className="w-3 h-3 rounded-full bg-terracotta border-2 border-surface dark:border-surface-dark block mx-auto -mt-1 mb-2"
                  />

                  <div className="relative bg-paper dark:bg-paper-dark aspect-[4/3] overflow-hidden border border-kraft-line/60 dark:border-[#443b31]">
                    {item.image_url ? (
                      <img
                        src={item.image_url}
                        alt={item.title}
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center text-xs text-ink/40">
                        No photo
                      </div>
                    )}

                    {isReturned && (
                      <span className="rubber-stamp text-forest border-forest bg-surface/90 absolute top-2.5 right-2.5">
                        RETURNED
                      </span>
                    )}
                  </div>

                  <div className="pt-3 px-1 space-y-1">
                    <div className="font-display font-bold text-base text-ink dark:text-ink-dark truncate">
                      {item.title}
                    </div>
                    <p className="font-hand text-lg text-ink/75 dark:text-ink-dark/75 leading-tight truncate">
                      {item.zone_name ? `found near ${item.zone_name}` : "found on campus"} · {item.event_date}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
