import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";
import { useRecordProgress } from "../api/projects.js";
import { useAuth } from "../context/AuthContext.jsx";
import ProjectDetail from "./ProjectDetail.jsx";

vi.mock("../context/AuthContext.jsx", () => ({ useAuth: vi.fn() }));
vi.mock("../api/projects.js", () => ({
  useProject: () => ({ data: { name: "Fixture site", status: "in_progress", progress_percent: "0.00" } }),
  useProgressUpdates: () => ({ data: { results: [] } }),
  useProjectTransition: () => ({}),
  useRecordProgress: vi.fn(),
}));

afterEach(cleanup);

function renderProgress(role) {
  useAuth.mockReturnValue({ user: { role } });
  const record = vi.fn().mockResolvedValue({ id: 99 });
  useRecordProgress.mockReturnValue({ mutateAsync: record, isPending: false });
  render(
    <MemoryRouter initialEntries={["/projects/42?tab=progress"]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes><Route path="/projects/:id" element={<ProjectDetail />} /></Routes>
    </MemoryRouter>,
  );
  return record;
}

test("PRJ-U: the engineer submits zero percent as a number, not a blank report", async () => {
  const record = renderProgress("site_engineer");
  const progress = screen.getByLabelText(/% complete/);
  expect(screen.getByRole("button", { name: "Record", exact: true }).disabled).toBe(true);
  fireEvent.change(progress, { target: { value: "0" } });
  fireEvent.change(screen.getByLabelText("Report date"), { target: { value: "2024-05-15" } });
  fireEvent.click(screen.getByRole("button", { name: "Record", exact: true }));

  await waitFor(() => expect(progress.value).toBe(""));
  expect(record).toHaveBeenCalledExactlyOnceWith({ percent_complete: 0, narrative: "", report_date: "2024-05-15" });
});

test("PRJ-U: a finance controller can read progress but cannot file it", () => {
  const record = renderProgress("finance_controller");
  expect(screen.getByText("No progress updates yet")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Record", exact: true })).toBeNull();
  expect(record).not.toHaveBeenCalled();
});
