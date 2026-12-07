import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { useCreateExpense } from "../api/budget.js";
import Expenses from "./Expenses.jsx";

vi.mock("../context/AuthContext.jsx", () => ({ useAuth: () => ({ user: { role: "finance_controller" } }) }));
vi.mock("../api/projects.js", () => ({ useProjects: () => ({ data: { results: [{ id: 42, name: "Fixture site" }] } }) }));
vi.mock("../api/budget.js", () => ({
  useExpenses: () => ({ data: { results: [] } }),
  useBudgetPlans: () => ({ data: { results: [] } }),
  useCreateExpense: vi.fn(),
}));
vi.mock("../components/projects/BudgetPlanner.jsx", () => ({ default: () => null }));

const createExpense = vi.fn();
const budgetError = {
  response: { data: { error: { error_code: "budget_confirmation_required", message: "Confirmation required." } } },
};

beforeEach(() => {
  createExpense.mockReset();
  useCreateExpense.mockReturnValue({ mutateAsync: createExpense, isPending: false });
});
afterEach(cleanup);

function submitExpense() {
  render(
    <MemoryRouter initialEntries={["/expenses?project=42"]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Expenses />
    </MemoryRouter>,
  );
  fireEvent.change(screen.getByLabelText(/Amount \(ETB\)/), { target: { value: "1100" } });
  fireEvent.change(screen.getByLabelText(/^Date/), { target: { value: "2024-05-15" } });
  fireEvent.click(screen.getByRole("button", { name: "Record expense" }));
}

test("BUD-U: cancel does not send a forced expense", async () => {
  createExpense.mockRejectedValueOnce(budgetError);
  submitExpense();

  await screen.findByRole("button", { name: "Record anyway" });
  expect(createExpense).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ project: 42, force: false }));
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(screen.queryByRole("button", { name: "Record anyway" })).toBeNull();
  expect(createExpense).toHaveBeenCalledTimes(1);
});

test("BUD-U: retry uses force only after explicit confirmation", async () => {
  createExpense.mockRejectedValueOnce(budgetError).mockResolvedValueOnce({ id: 99 });
  submitExpense();

  const confirm = await screen.findByRole("button", { name: "Record anyway" });
  expect(createExpense).toHaveBeenCalledTimes(1);
  const [original] = createExpense.mock.calls[0];
  fireEvent.click(confirm);
  await waitFor(() => expect(screen.queryByRole("button", { name: "Record anyway" })).toBeNull());
  expect(createExpense).toHaveBeenCalledTimes(2);
  expect(createExpense).toHaveBeenNthCalledWith(2, { ...original, force: true });
});

test("BUD-U: other errors never offer an overspend override", async () => {
  createExpense.mockRejectedValueOnce(new Error("Unable to reach the API"));
  submitExpense();

  await screen.findByText("Unable to reach the API");
  expect(screen.queryByRole("button", { name: "Record anyway" })).toBeNull();
  expect(createExpense).toHaveBeenCalledTimes(1);
});
