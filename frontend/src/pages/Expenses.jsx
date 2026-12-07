import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLES } from "../utils/roles.js";
import BudgetPlanner from "../components/projects/BudgetPlanner.jsx";
import { useProjects } from "../api/projects.js";
import { useExpenses, useCreateExpense, useBudgetPlans } from "../api/budget.js";
import { errorMessage } from "../lib/apiClient.js";
import { formatCurrency, formatDate } from "../utils/format.js";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";

const today = () => new Date().toISOString().slice(0, 10);
const EMPTY = { project: "", category: "", amount: "", expense_date: today(), description: "" };

function BudgetSummary({ plan }) {
  const pct = plan.total_amount > 0
    ? Math.min(100, Math.round((Number(plan.total_spent) / Number(plan.total_amount)) * 100))
    : 0;
  const overish = pct >= (plan.alert_threshold_percent ?? 90);
  return (
    <div className="card">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-semibold">Budget summary</h3>
        <span className={`text-sm font-medium ${overish ? "text-status-atrisk" : "text-status-healthy"}`}>{pct}% used</span>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[["Planned", plan.total_amount], ["Spent", plan.total_spent], ["Remaining", plan.total_remaining]].map(([l, v]) => (
          <div key={l}>
            <div className="text-xs text-slate-400">{l}</div>
            <div className="text-lg font-semibold">{formatCurrency(v)}</div>
          </div>
        ))}
      </div>
      <div className="mt-3 h-2 rounded-full bg-slate-100 dark:bg-slate-700">
        <div className={`h-full rounded-full ${overish ? "bg-status-atrisk" : "bg-brand"}`} style={{ width: `${pct}%` }} />
      </div>
      {(plan.categories || []).length > 0 && (
        <div className="mt-4 space-y-2">
          {plan.categories.map((c) => {
            const cpct = Number(c.planned_amount) > 0
              ? Math.min(100, Math.round((Number(c.actual_spent) / Number(c.planned_amount)) * 100)) : 0;
            return (
              <div key={c.id}>
                <div className="mb-1 flex flex-wrap justify-between gap-x-3 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                  <span>{c.name}</span>
                  <span>{formatCurrency(c.actual_spent)} / {formatCurrency(c.planned_amount)}</span>
                </div>
                <div className="h-1.5 rounded-full bg-slate-100 dark:bg-slate-700">
                  <div className={`h-full rounded-full ${cpct >= 100 ? "bg-status-blocked" : "bg-brand"}`} style={{ width: `${cpct}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function Expenses() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const canPlan = [ROLES.CLIENT_ADMIN, ROLES.FINANCE_CONTROLLER, ROLES.CONTRACTOR_ADMIN, ROLES.CONTRACTOR_PM].includes(user?.role);
  const canExpense = canPlan || user?.role === ROLES.SITE_ENGINEER;
  const { data: projects } = useProjects();
  const [form, setForm] = useState({ ...EMPTY, project: params.get("project") || "" });
  const { data: expenses, isLoading } = useExpenses(form.project ? { project: form.project } : {});
  const { data: plansData } = useBudgetPlans(form.project ? { project: form.project } : {});
  const createExpense = useCreateExpense();
  const [error, setError] = useState("");
  const [confirmOver, setConfirmOver] = useState(false);

  const plan = (plansData?.results || []).find((plan) => String(plan.project) === String(form.project)) || null;
  const categories = plan?.categories || [];

  const update = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const onProjectChange = (e) => setForm((f) => ({ ...f, project: e.target.value, category: "" }));

  async function submit(force = false) {
    setError("");
    try {
      await createExpense.mutateAsync({
        project: Number(form.project),
        amount: form.amount,
        expense_date: form.expense_date,
        description: form.description,
        category: form.category || null,
        force,
      });
      setForm((f) => ({ ...EMPTY, project: f.project }));
      setConfirmOver(false);
    } catch (err) {
      const code = err?.response?.data?.error?.error_code;
      if (code === "budget_confirmation_required" && !force) {
        setConfirmOver(true);
      }
      setError(errorMessage(err, "Could not record expense."));
    }
  }

  const onSubmit = (e) => { e.preventDefault(); submit(false); };

  const projectList = projects?.results || [];
  const valid = form.project && form.amount && form.expense_date;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Expenses</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Record and review project expenditure.</p>
      </div>

      {form.project && plan && <BudgetSummary plan={plan} />}
      {canPlan && plan && !plan.is_approved && <BudgetPlanner key={plan.id} plan={plan} />}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        {/* Record form */}
        <div className="card xl:col-span-1">
          <h3 className="mb-3 font-semibold">{canExpense ? "Record expense" : "Filter expenses"}</h3>
          {error && <div className="mb-3 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950/40 dark:text-rose-300">{error}</div>}
          <form onSubmit={onSubmit} className="space-y-3">
            <div>
              <label className="label" htmlFor="expense-project">Project *</label>
              <select id="expense-project" className="input" required value={form.project} onChange={onProjectChange}>
                <option value="">Select a project…</option>
                {projectList.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </div>
            {canExpense && <>
            <div>
              <label className="label">Category</label>
              <select className="input" value={form.category} onChange={update("category")} disabled={!categories.length}>
                <option value="">{categories.length ? "Uncategorised" : "No budget plan / categories"}</option>
                {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="expense-amount">Amount (ETB) *</label>
              <input id="expense-amount" className="input" type="number" min="0" step="0.01" required value={form.amount} onChange={update("amount")} />
            </div>
            <div>
              <label className="label" htmlFor="expense-date">Date *</label>
              <input id="expense-date" className="input" type="date" required value={form.expense_date} onChange={update("expense_date")} />
            </div>
            <div>
              <label className="label" htmlFor="expense-description">Description</label>
              <input id="expense-description" className="input" value={form.description} onChange={update("description")} />
            </div>
            {confirmOver ? (
              <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
                <p>This expense exceeds the remaining budget. Record it anyway?</p>
                <div className="flex gap-2">
                  <button type="button" className="btn-primary flex-1" onClick={() => submit(true)} disabled={createExpense.isPending}>
                    {createExpense.isPending ? <Spinner /> : "Record anyway"}
                  </button>
                  <button type="button" className="btn-ghost flex-1" onClick={() => setConfirmOver(false)}>Cancel</button>
                </div>
              </div>
            ) : (
              <button type="submit" className="btn-primary w-full" disabled={!valid || createExpense.isPending}>
                {createExpense.isPending ? <Spinner /> : "Record expense"}
              </button>
            )}
            </>}
          </form>
        </div>

        {/* List */}
        <div className="card table-scroll xl:col-span-2">
          <h3 className="mb-3 font-semibold">{form.project ? "Project expenses" : "All recent expenses"}</h3>
          {isLoading ? (
            <div className="flex h-32 items-center justify-center text-brand"><Spinner /></div>
          ) : (expenses?.results || []).length === 0 ? (
            <EmptyState title="No expenses" message="Recorded expenses will appear here." />
          ) : (
            <table className="min-w-full text-sm">
              <thead className="border-b border-slate-100 text-left text-slate-500 dark:border-slate-700">
                <tr>
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2">Description</th>
                  <th className="px-3 py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody>
                {expenses.results.map((e) => (
                  <tr key={e.id} className="border-b border-slate-50 dark:border-slate-700/50">
                    <td className="px-3 py-2 text-slate-500">{formatDate(e.expense_date)}</td>
                    <td className="px-3 py-2">{e.category_name || "—"}</td>
                    <td className="px-3 py-2">{e.description || "—"}</td>
                    <td className="px-3 py-2 text-right font-medium">{formatCurrency(e.amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
