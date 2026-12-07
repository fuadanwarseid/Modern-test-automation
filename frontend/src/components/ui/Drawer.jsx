// Right-hand side-drawer modal (desktop) / full-screen sheet (mobile),
// used for create/edit forms per SRS §4.10 (project creation form).
import { useEffect, useId, useRef } from "react";
import Icon from "./Icon.jsx";

const WIDTHS = {
  md: "sm:max-w-md",
  lg: "sm:max-w-2xl",
  xl: "sm:max-w-4xl",
};

export default function Drawer({ open, onClose, title, children, size = "md" }) {
  const titleId = useId();
  const panel = useRef(null);
  const close = useRef(onClose);
  close.current = onClose;

  useEffect(() => {
    if (!open) return;
    const previousFocus = document.activeElement;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    panel.current?.focus();
    const handleKey = (event) => {
      if (event.key === "Escape") close.current();
      if (event.key !== "Tab") return;
      const controls = [...panel.current.querySelectorAll('button, a[href], input, select, textarea, [tabindex="0"]')]
        .filter((el) => !el.disabled && el.getClientRects().length);
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (!first) {
        event.preventDefault();
      } else if (event.shiftKey && (document.activeElement === first || document.activeElement === panel.current)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", handleKey);
      previousFocus?.focus();
    };
  }, [open]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      <div
        className="absolute inset-0 bg-slate-900/40 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden
      />
      <div ref={panel} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}
        className={`relative z-50 flex h-full min-h-0 w-full flex-col bg-white shadow-xl outline-none
                    dark:bg-slate-800 sm:rounded-l-card animate-[slidein_.2s_ease-in-out] ${WIDTHS[size] || WIDTHS.md}`}>
        <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-100 px-4 py-3 sm:px-5 sm:py-4
                           dark:border-slate-700">
          <h2 id={titleId} className="min-w-0 text-lg font-semibold">{title}</h2>
          <button
            onClick={onClose}
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700"
            aria-label="Close"
          >
            <Icon name="close" className="h-5 w-5" />
          </button>
        </header>
        <div className="min-h-0 min-w-0 flex-1 overflow-y-auto overscroll-contain px-4 pt-4 pb-[max(1rem,env(safe-area-inset-bottom))] sm:px-5">{children}</div>
      </div>
    </div>
  );
}
