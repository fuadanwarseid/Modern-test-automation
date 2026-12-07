import { useApprovePlan } from "../../api/budget.js";
import { errorMessage } from "../../lib/apiClient.js";

export default function BudgetPlanner({ plan }) {
  const approval = useApprovePlan(plan.id);
  return (
    <section className="card space-y-2">
      <h2 className="font-semibold">Approve budget</h2>
      <p>Approve the synthetic plan before recording an expense for this worksite.</p>
      {approval.isError && <p role="alert">{errorMessage(approval.error, "The plan could not be approved.")}</p>}
      <button type="button" className="btn-primary" disabled={approval.isPending} onClick={() => approval.mutate()}>
        Approve budget plan
      </button>
    </section>
  );
}
