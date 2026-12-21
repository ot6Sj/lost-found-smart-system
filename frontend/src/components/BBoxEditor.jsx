import { useRef, useState } from "react";
import { RotateCcw, Move } from "lucide-react";

/**
 * Interactive bounding-box editor with:
 * - Drag to move the whole box or draw a new one
 * - 44px touch-friendly corner resize handles
 * - Full keyboard support: Arrow keys move, Shift+Arrow keys resize
 * - "Reset to auto" button
 */
export default function BBoxEditor({
  src,
  value,
  autoValue = null,
  onChange,
  onResetAuto,
  label = "Is this your object? Drag or resize the frame.",
  dark = false,
}) {
  const imgRef = useRef(null);
  const [naturalSize, setNaturalSize] = useState({ w: 1, h: 1 });
  const [dragState, setDragState] = useState(null); // { mode: 'draw'|'move'|'nw'|'ne'|'sw'|'se', startPt, origBox }

  function clampBox(b) {
    const minSize = 16;
    const x = Math.max(0, Math.min(naturalSize.w - minSize, Math.round(b[0])));
    const y = Math.max(0, Math.min(naturalSize.h - minSize, Math.round(b[1])));
    const w = Math.max(minSize, Math.min(naturalSize.w - x, Math.round(b[2])));
    const h = Math.max(minSize, Math.min(naturalSize.h - y, Math.round(b[3])));
    return [x, y, w, h];
  }

  function getPoint(e) {
    const rect = imgRef.current.getBoundingClientRect();
    const scaleX = naturalSize.w / Math.max(1, rect.width);
    const scaleY = naturalSize.h / Math.max(1, rect.height);
    const x = Math.max(0, Math.min(naturalSize.w, (e.clientX - rect.left) * scaleX));
    const y = Math.max(0, Math.min(naturalSize.h, (e.clientY - rect.top) * scaleY));
    return { x, y };
  }

  function startDrag(e, mode) {
    if (!imgRef.current) return;
    e.stopPropagation();
    e.currentTarget.setPointerCapture?.(e.pointerId);
    const pt = getPoint(e);
    setDragState({ mode, startPt: pt, origBox: value ? [...value] : [pt.x, pt.y, 1, 1] });
  }

  function handlePointerMove(e) {
    if (!dragState || !imgRef.current) return;
    const pt = getPoint(e);
    const dx = pt.x - dragState.startPt.x;
    const dy = pt.y - dragState.startPt.y;
    const [ox, oy, ow, oh] = dragState.origBox;

    let next = [ox, oy, ow, oh];
    if (dragState.mode === "draw") {
      next = [
        Math.min(dragState.startPt.x, pt.x),
        Math.min(dragState.startPt.y, pt.y),
        Math.max(16, Math.abs(dx)),
        Math.max(16, Math.abs(dy)),
      ];
    } else if (dragState.mode === "move") {
      next = [ox + dx, oy + dy, ow, oh];
    } else if (dragState.mode === "nw") {
      next = [ox + dx, oy + dy, ow - dx, oh - dy];
    } else if (dragState.mode === "ne") {
      next = [ox, oy + dy, ow + dx, oh - dy];
    } else if (dragState.mode === "sw") {
      next = [ox + dx, oy, ow - dx, oh + dy];
    } else if (dragState.mode === "se") {
      next = [ox, oy, ow + dx, oh + dy];
    }
    onChange && onChange(clampBox(next));
  }

  function handlePointerUp() {
    setDragState(null);
  }

  function handleKeyDown(e) {
    if (!value || !onChange) return;
    const step = e.altKey ? 1 : 10;
    const [x, y, w, h] = value;
    let next = null;

    if (e.shiftKey) {
      if (e.key === "ArrowRight") next = [x, y, w + step, h];
      if (e.key === "ArrowLeft") next = [x, y, w - step, h];
      if (e.key === "ArrowDown") next = [x, y, w, h + step];
      if (e.key === "ArrowUp") next = [x, y, w, h - step];
    } else {
      if (e.key === "ArrowRight") next = [x + step, y, w, h];
      if (e.key === "ArrowLeft") next = [x - step, y, w, h];
      if (e.key === "ArrowDown") next = [x, y + step, w, h];
      if (e.key === "ArrowUp") next = [x, y - step, w, h];
    }

    if (next) {
      e.preventDefault();
      onChange(clampBox(next));
    }
  }

  const overlayStyle =
    value && naturalSize.w > 1 && naturalSize.h > 1
      ? {
          left: `${(value[0] / naturalSize.w) * 100}%`,
          top: `${(value[1] / naturalSize.h) * 100}%`,
          width: `${(value[2] / naturalSize.w) * 100}%`,
          height: `${(value[3] / naturalSize.h) * 100}%`,
        }
      : null;

  const textMuted = dark ? "text-slate-400" : "text-slate-600";
  const borderCls = dark ? "border-[#232e3d]" : "border-slate-300";

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className={`flex items-center gap-1.5 ${textMuted}`}>
          <Move className="w-3.5 h-3.5 text-intel" />
          {label}
        </span>
        {(value || autoValue) && (
          <button
            type="button"
            onClick={() => {
              if (onResetAuto) onResetAuto();
              else if (autoValue && onChange) onChange(autoValue);
              else if (onChange) onChange(null);
            }}
            className="inline-flex items-center gap-1 px-2 py-1 ui-ctrl border border-slate-300 dark:border-slate-700 text-xs font-medium text-action hover:bg-action-soft transition-colors"
          >
            <RotateCcw className="w-3 h-3" /> Reset to auto
          </button>
        )}
      </div>

      <div
        tabIndex={0}
        role="application"
        aria-label="Bounding box editor. Use arrow keys to move, Shift plus arrow keys to resize."
        onKeyDown={handleKeyDown}
        className={`relative select-none touch-none bg-slate-950 ui-ctrl overflow-hidden border ${borderCls} cursor-crosshair focus:outline-none focus:ring-2 focus:ring-action`}
        onPointerDown={(e) => startDrag(e, "draw")}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
      >
        <img
          ref={imgRef}
          src={src}
          alt="Object localization editor"
          draggable={false}
          className="w-full h-auto block"
          onLoad={(e) => {
            setNaturalSize({
              w: e.currentTarget.naturalWidth || 1,
              h: e.currentTarget.naturalHeight || 1,
            });
          }}
        />

        {overlayStyle && (
          <div
            onPointerDown={(e) => startDrag(e, "move")}
            className="absolute border-2 border-intel bg-intel/20 cursor-move"
            style={overlayStyle}
          >
            {/* 44px touch-friendly corner handles */}
            {[
              { corner: "nw", cls: "-top-[22px] -left-[22px] cursor-nwse-resize" },
              { corner: "ne", cls: "-top-[22px] -right-[22px] cursor-nesw-resize" },
              { corner: "sw", cls: "-bottom-[22px] -left-[22px] cursor-nesw-resize" },
              { corner: "se", cls: "-bottom-[22px] -right-[22px] cursor-nwse-resize" },
            ].map(({ corner, cls }) => (
              <button
                key={corner}
                type="button"
                aria-label={`Resize ${corner} corner`}
                onPointerDown={(e) => startDrag(e, corner)}
                className={`absolute w-[44px] h-[44px] flex items-center justify-center bg-transparent ${cls}`}
              >
                <span className="w-3.5 h-3.5 rounded-full bg-white border-2 border-intel shadow-sm" />
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
        <span className={textMuted}>Keyboard: Arrows move · Shift+Arrows resize</span>
        {value && <span className="font-mono text-intel font-medium">bbox [{value.join(", ")}]</span>}
      </div>
    </div>
  );
}
