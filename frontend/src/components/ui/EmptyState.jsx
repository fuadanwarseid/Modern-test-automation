import Icon from "./Icon.jsx";

// Informative empty-state placeholder instead of a blank screen (SRS §4.13.1).
export default function EmptyState({ title = "Nothing here yet", message, action }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-card border border-dashed
                    border-slate-200 bg-white/70 px-5 py-14 text-center dark:border-slate-700 dark:bg-slate-800/50">
      <span className="mb-1 rounded-2xl border border-slate-100 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-800"><Icon name="inbox" className="h-7 w-7 text-slate-400" strokeWidth={1.5} /></span>
      <h3 className="font-medium text-slate-700 dark:text-slate-200">{title}</h3>
      {message && <p className="max-w-sm text-sm text-slate-500">{message}</p>}
      {action}
    </div>
  );
}
