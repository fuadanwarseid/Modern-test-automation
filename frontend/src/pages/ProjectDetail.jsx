import { useState } from "react";
import { useParams } from "react-router-dom";
import { useProject, useProgressUpdates, useRecordProgress } from "../api/projects.js";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLES } from "../utils/roles.js";
import { errorMessage } from "../lib/apiClient.js";
import { formatDate } from "../utils/format.js";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";

export default function ProjectDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: project, isLoading } = useProject(id);
  if (isLoading) return <Spinner />;
  if (!project) return <EmptyState title="Project unavailable" message="Choose a project shared with your tenant." />;
  return (
    <section className="space-y-4">
      <header className="card">
        <h1>{project.name}</h1>
        <p>Current site progress: <strong>{project.progress_percent}%</strong></p>
      </header>
      <ProgressTab id={id} canWrite={user?.role === ROLES.SITE_ENGINEER} />
    </section>
  );
}


function ProgressTab({ id, canWrite }) {
  const { data, isLoading } = useProgressUpdates(id);
  const record = useRecordProgress(id);
  const [form, setForm] = useState({ percent_complete: "", narrative: "", report_date: new Date().toISOString().slice(0, 10) });
  const [err, setErr] = useState("");
  const update = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const updates = data?.results || [];

  async function onSubmit(e) {
    e.preventDefault();
    setErr("");
    try {
      await record.mutateAsync({
        percent_complete: Number(form.percent_complete),
        narrative: form.narrative,
        report_date: form.report_date,
      });
      setForm((f) => ({ ...f, percent_complete: "", narrative: "" }));
    } catch (e2) {
      setErr(errorMessage(e2, "Could not record progress."));
    }
  }

  return (
    <div className="space-y-4">
      {canWrite && (
        <form onSubmit={onSubmit} className="card space-y-3">
          <h3 className="font-semibold">Record progress</h3>
          <label className="block"><span className="label">Report date</span><input className="input max-w-xs" type="date" required max={new Date().toISOString().slice(0, 10)} value={form.report_date} onChange={update("report_date")} /></label>
          {err && <div className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{err}</div>}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <div>
              <label className="label" htmlFor="progress-percent">% complete *</label>
              <input id="progress-percent" className="input" type="number" min="0" max="100" step="0.01" required
                value={form.percent_complete} onChange={update("percent_complete")} />
            </div>
            <div className="sm:col-span-3">
              <label className="label" htmlFor="progress-narrative">Narrative</label>
              <input id="progress-narrative" className="input" value={form.narrative} onChange={update("narrative")}
                placeholder="What was achieved in this period?" />
            </div>
          </div>
          <button type="submit" className="btn-primary" disabled={form.percent_complete === "" || record.isPending}>
            {record.isPending ? <Spinner /> : "Record"}
          </button>
        </form>
      )}

      {isLoading ? (
        <div className="flex h-32 items-center justify-center text-brand"><Spinner /></div>
      ) : updates.length === 0 ? (
        <EmptyState title="No progress updates yet" message="Log progress to build a project timeline." />
      ) : (
        <div className="space-y-3">
          {updates.map((u) => (
            <div key={u.id} className="card">
              <div className="page-header">
                <span className="font-semibold text-brand dark:text-gold">{u.percent_complete}%</span>
                <span className="text-xs text-slate-400">{formatDate(u.report_date)} · {u.reported_by_name || "—"}</span>
              </div>
              {u.narrative && <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{u.narrative}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
