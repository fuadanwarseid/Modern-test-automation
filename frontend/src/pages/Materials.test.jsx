import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { useCreateMovement } from "../api/materials.js";
import Materials from "./Materials.jsx";

vi.mock("../context/AuthContext.jsx", () => ({ useAuth: () => ({ user: { role: "site_engineer" } }) }));
vi.mock("../api/projects.js", () => ({ useProjects: () => ({ data: { results: [{ id: 42, name: "Fixture site" }] } }) }));
vi.mock("../api/materials.js", () => ({
  useMaterials: () => ({ data: { results: [{ id: 12, name: "Fixture cement", unit: "bag", balance: "10.00" }] } }),
  useMovements: () => ({ data: { results: [] } }),
  useCreateMaterial: () => ({}),
  useCreateMovement: vi.fn(),
}));

afterEach(cleanup);

test("MAT-U: a withdrawal sends a destination but no stock-in purchase data", async () => {
  const recordMovement = vi.fn().mockResolvedValue({ id: 99 });
  useCreateMovement.mockReturnValue({ mutateAsync: recordMovement, isPending: false });
  render(<Materials />);
  fireEvent.click(screen.getByRole("button", { name: "Record movement" }));
  const panel = within(screen.getByRole("dialog", { name: "Record stock movement" }));
  fireEvent.change(panel.getByLabelText(/^Material/), { target: { value: "12" } });
  fireEvent.change(panel.getByPlaceholderText(/Abay Trading/), { target: { value: "Fixture supplier" } });
  fireEvent.change(panel.getByLabelText(/^Type/), { target: { value: "out" } });
  fireEvent.change(panel.getByLabelText(/Project \(for stock-out\)/), { target: { value: "42" } });
  fireEvent.change(panel.getByLabelText(/^Quantity/), { target: { value: "7.25" } });
  fireEvent.click(panel.getByRole("button", { name: "Record movement" }));

  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(recordMovement).toHaveBeenCalledTimes(1);
  const [payload] = recordMovement.mock.calls[0];
  expect(payload).toMatchObject({ material: 12, project: 42, quantity: "7.25", movement_type: "out" });
  expect(payload).not.toHaveProperty("supplier");
  expect(payload).not.toHaveProperty("unit_cost");
});
