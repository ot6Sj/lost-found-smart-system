import { useState } from "react";
import { X, Maximize2 } from "lucide-react";

/**
 * Warm Workbench thumbnail strip of pipeline steps.
 * Clicking any thumbnail opens it full size.
 */
export default function StepStrip({ steps }) {
  const [selected, setSelected] = useState(null);

  if (!steps || steps.length === 0) return null;

  return (
    <>
      <div className="flex gap-3 overflow-x-auto pb-2 snap-x">
        {steps.map((item, idx) => (
          <button
            key={`${item.step}-${item.title}-${idx}`}
            type="button"
            onClick={() => setSelected(item)}
            className="group shrink-0 w-40 snap-start ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] hover:border-terracotta overflow-hidden text-left transition-colors"
          >
            <div className="px-2.5 py-1.5 border-b border-kraft-line/70 dark:border-[#443b31] flex items-center justify-between text-[10px]">
              <span className="font-semibold text-terracotta">Étape {item.step}</span>
              <Maximize2 className="w-3 h-3 text-ink/40 dark:text-ink-dark/40 opacity-0 group-hover:opacity-100 transition-opacity" />
            </div>
            <div className="bg-paper dark:bg-paper-dark h-24 flex items-center justify-center p-1.5">
              <img src={item.image} alt={item.title} className="max-h-full max-w-full object-contain" />
            </div>
            <div className="px-2.5 py-1.5 text-[11px] font-medium text-ink/80 dark:text-ink-dark/80 truncate">
              {item.title}
            </div>
          </button>
        ))}
      </div>

      {selected && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={selected.title}
          onClick={() => setSelected(null)}
          className="fixed inset-0 z-50 bg-ink/70 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="ui-card bg-surface dark:bg-surface-dark border border-kraft-line dark:border-[#443b31] max-w-4xl w-full overflow-hidden"
          >
            <div className="px-4 py-3 border-b border-kraft-line dark:border-[#443b31] flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-terracotta mr-2">Étape {selected.step}</span>
                <span className="font-display text-sm font-bold text-ink dark:text-ink-dark">{selected.title}</span>
              </div>
              <button
                type="button"
                aria-label="Close preview"
                onClick={() => setSelected(null)}
                className="p-1.5 ui-ctrl text-ink/60 dark:text-ink-dark/60 hover:bg-kraft/50 dark:hover:bg-kraft-dark"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-4 bg-paper dark:bg-paper-dark flex items-center justify-center max-h-[75vh]">
              <img src={selected.image} alt={selected.title} className="max-h-[70vh] w-auto object-contain" />
            </div>
          </div>
        </div>
      )}
    </>
  );
}
