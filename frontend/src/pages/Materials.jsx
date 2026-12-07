import { useState } from "react";
import { useMaterials, useCreateMaterial, useMovements, useCreateMovement } from "../api/materials.js";
import { useProjects } from "../api/projects.js";
import { useAuth } from "../context/AuthContext.jsx";
import { errorMessage } from "../lib/apiClient.js";
import { hasRole, ROLES } from "../utils/roles.js";
import { formatCurrency, formatDate, formatNumber } from "../utils/format.js";
import Drawer from "../components/ui/Drawer.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";
import Spinner from "../components/ui/Spinner.jsx";

const WRITE_ROLES = [ROLES.CONTRACTOR_ADMIN, ROLES.CONTRACTOR_PM, ROLES.SITE_ENGINEER];
const EMPTY_MAT = { name: "", unit: "", min_threshold: "", unit_price: "" };
const EMPTY_MOVE = { material: "", movement_type: "in", quantity: "", project: "", note: "",
                     supplier: "", unit_cost: "" };

export default function Materials() {
  const { user } = useAuth();
  const { data, isLoading } = useMaterials();
  const { data: movements } = useMovements();
  const { data: projects } = useProjects();
  const createMaterial = useCreateMaterial();
  const createMovement = useCreateMovement();
  const [matOpen, setMatOpen] = useState(false);
  const [moveOpen, setMoveOpen] = useState(false);
  const [mat, setMat] = useState(EMPTY_MAT);
  const [move, setMove] = useState(EMPTY_MOVE);
  const [error, setError] = useState("");

  const canWrite = hasRole(user, WRITE_ROLES);
  const materials = data?.results || [];
  const projectList = projects?.results || [];
  const setM = (k) => (e) => setMat((f) => ({ ...f, [k]: e.target.value }));
  const setV = (k) => (e) => setMove((f) => ({ ...f, [k]: e.target.value }));

  async function submitMaterial(e) {
    e.preventDefault();
    setError("");
    try {
      await createMaterial.mutateAsync({
        name: mat.name,
        unit: mat.unit,
        min_threshold: mat.min_threshold || 0,
        unit_price: mat.unit_price || null,
      });
      setMat(EMPTY_MAT);
      setMatOpen(false);
    } catch (err) {
      setError(errorMessage(err, "Could not add material."));
    }
  }

  async function submitMovement(e) {
    e.preventDefault();
    setError("");
    try {
      await createMovement.mutateAsync({
        material: Number(move.material),
        movement_type: move.movement_type,
        quantity: move.quantity,
        project: move.project ? Number(move.project) : null,
        note: move.note,
        // The API rejects these on a stock-out, so only send them on a stock-in.
        ...(move.movement_type === "in"
          ? { supplier: move.supplier, unit_cost: move.unit_cost || null }
          : {}),
      });
      setMove(EMPTY_MOVE);
      setMoveOpen(false);
    } catch (err) {
      setError(errorMessage(err, "Could not record movement."));
    }
  }

  const lowCount = materials.filter((m) => m.is_below_threshold).length;

  return (
    <div className="space-y-6">
      <div className="page-header">
        <div>
          <h1 className="text-2xl font-semibold">Materials</h1>
          <p className="text-sm text-slate-500">
            {data?.count ?? 0} item(s){lowCount ? ` · ${lowCount} below threshold` : ""}
          </p>
        </div>
        {canWrite && (
          <div className="page-actions">
            <button className="btn-ghost" onClick={() => setMoveOpen(true)}>Record movement</button>
            <button className="btn-primary" onClick={() => setMatOpen(true)}>+ New Material</button>
          </div>
        )}
      </div>

      {isLoading ? (
        <div className="flex h-48 items-center justify-center text-brand"><Spinner className="h-7 w-7" /></div>
      ) : materials.length === 0 ? (
        <EmptyState title="No materials yet"
          message="Add materials to your catalogue and track stock with stock-in / stock-out movements." />
      ) : (
        <div className="card table-scroll p-0">
          <table className="min-w-full text-sm">
            <thead className="border-b border-slate-100 text-left text-slate-500 dark:border-slate-700">
              <tr>
                <th className="px-4 py-3">Material</th>
                <th className="px-4 py-3">Unit</th>
                <th className="px-4 py-3 text-right">Balance</th>
                <th className="px-4 py-3 text-right">Threshold</th>
                <th className="px-4 py-3 text-right">Unit price</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {materials.map((m) => (
                <tr key={m.id} className="border-b border-slate-50 hover:bg-slate-50 dark:border-slate-700/50 dark:hover:bg-slate-700/30">
                  <td className="px-4 py-3 font-medium">{m.name}</td>
                  <td className="px-4 py-3 text-slate-500">{m.unit}</td>
                  <td className="px-4 py-3 text-right font-medium">{formatNumber(m.balance, 2)}</td>
                  <td className="px-4 py-3 text-right text-slate-500">{formatNumber(m.min_threshold, 2)}</td>
                  <td className="px-4 py-3 text-right">{m.unit_price ? formatCurrency(m.unit_price) : "—"}</td>
                  <td className="px-4 py-3">
                    {m.is_below_threshold ? (
                      <span className="inline-flex rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-medium text-rose-700">
                        Low stock
                      </span>
                    ) : (
                      <span className="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                        In stock
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Recent movements */}
      {(movements?.results || []).length > 0 && (
        <div className="card table-scroll">
          <h3 className="mb-3 font-semibold">Recent movements</h3>
          <table className="min-w-full text-sm">
            <thead className="border-b border-slate-100 text-left text-slate-500 dark:border-slate-700">
              <tr>
                <th className="px-3 py-2">Date</th>
                <th className="px-3 py-2">Material</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2 text-right">Qty</th>
                <th className="px-3 py-2">Supplier</th>
                <th className="px-3 py-2 text-right">Unit cost</th>
                <th className="px-3 py-2">Note</th>
              </tr>
            </thead>
            <tbody>
              {movements.results.slice(0, 10).map((mv) => (
                <tr key={mv.id} className="border-b border-slate-50 dark:border-slate-700/50">
                  <td className="px-3 py-2 text-slate-500">{formatDate(mv.created_at)}</td>
                  <td className="px-3 py-2">{mv.material_name}</td>
                  <td className="px-3 py-2">
                    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                      mv.movement_type === "in" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-700"
                    }`}>
                      {mv.movement_type_display}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-right">{formatNumber(mv.quantity, 2)}</td>
                  <td className="px-3 py-2 text-slate-500">{mv.supplier || "—"}</td>
                  <td className="px-3 py-2 text-right text-slate-500">
                    {mv.unit_cost ? formatNumber(mv.unit_cost, 2) : "—"}
                  </td>
                  <td className="px-3 py-2 text-slate-500">{mv.note || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* New material */}
      <Drawer open={matOpen} onClose={() => setMatOpen(false)} title="New Material">
        {error && <div className="mb-4 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</div>}
        <form onSubmit={submitMaterial} className="space-y-4">
          <div>
            <label className="label">Name *</label>
            <input className="input" required value={mat.name} onChange={setM("name")} />
          </div>
          <div>
            <label className="label">Unit of measure *</label>
            <input className="input" required placeholder="bag, m³, kg…" value={mat.unit} onChange={setM("unit")} />
          </div>
          <div className="form-grid">
            <div>
              <label className="label">Min threshold</label>
              <input className="input" type="number" min="0" step="0.01" value={mat.min_threshold} onChange={setM("min_threshold")} />
            </div>
            <div>
              <label className="label">Unit price (ETB)</label>
              <input className="input" type="number" min="0" step="0.01" value={mat.unit_price} onChange={setM("unit_price")} />
            </div>
          </div>
          <p className="text-xs text-slate-400">Opening balance is 0 — add stock with a stock-in movement.</p>
          <button type="submit" className="btn-primary w-full" disabled={!mat.name || !mat.unit || createMaterial.isPending}>
            {createMaterial.isPending ? <Spinner /> : "Add Material"}
          </button>
        </form>
      </Drawer>

      {/* Record movement */}
      <Drawer open={moveOpen} onClose={() => setMoveOpen(false)} title="Record stock movement">
        {error && <div className="mb-4 rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</div>}
        <form onSubmit={submitMovement} className="space-y-4">
          <div>
            <label className="label" htmlFor="movement-material">Material *</label>
            <select id="movement-material" className="input" required value={move.material} onChange={setV("material")}>
              <option value="">Select a material…</option>
              {materials.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
          </div>
          <div className="form-grid">
            <div>
              <label className="label" htmlFor="movement-type">Type *</label>
              <select id="movement-type" className="input" value={move.movement_type} onChange={setV("movement_type")}>
                <option value="in">Stock In</option>
                <option value="out">Stock Out</option>
              </select>
            </div>
            <div>
              <label className="label" htmlFor="movement-quantity">Quantity *</label>
              <input id="movement-quantity" className="input" type="number" min="0" step="0.01" required value={move.quantity} onChange={setV("quantity")} />
            </div>
          </div>
          <div>
            <label className="label" htmlFor="movement-project">Project (for stock-out)</label>
            <select id="movement-project" className="input" value={move.project} onChange={setV("project")}>
              <option value="">—</option>
              {projectList.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </div>
          {/* Purchase provenance — only on a stock-in. This is the price history
              the engine's preferred-supplier recommendation reads (SRS §6.3). */}
          {move.movement_type === "in" && (
            <div className="form-grid">
              <div>
                <label className="label">Supplier</label>
                <input className="input" placeholder="e.g. Abay Trading"
                  value={move.supplier} onChange={setV("supplier")} />
              </div>
              <div>
                <label className="label">Unit cost (ETB)</label>
                <input className="input" type="number" min="0" step="0.01"
                  value={move.unit_cost} onChange={setV("unit_cost")} />
              </div>
            </div>
          )}
          {move.movement_type === "in" && (
            <p className="text-xs text-slate-400">
              Recording the supplier and price builds the history behind the
              preferred-supplier recommendation.
            </p>
          )}
          <div>
            <label className="label">Note</label>
            <input className="input" value={move.note} onChange={setV("note")} />
          </div>
          <button type="submit" className="btn-primary w-full" disabled={!move.material || !move.quantity || createMovement.isPending}>
            {createMovement.isPending ? <Spinner /> : "Record movement"}
          </button>
        </form>
      </Drawer>
    </div>
  );
}
