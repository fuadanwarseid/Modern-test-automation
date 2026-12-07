import { expect, test } from "./fixtures.js";

test("MAT-E: reject an oversized withdrawal, then record stock and show low balance", async ({ page, site, signIn }) => {
  await signIn(site.engineerEmail);
  await Promise.all([
    page.waitForResponse((response) => new URL(response.url()).pathname === "/api/v1/materials/" &&
      response.request().method() === "GET" && response.ok()),
    page.goto("/materials"),
  ]);
  const balanceRow = page.getByRole("row").filter({ has: page.getByRole("cell", { name: site.materialName, exact: true }) });
  await expect(balanceRow.getByRole("cell", { name: "10", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Record movement" }).click();
  const drawer = page.getByRole("dialog", { name: "Record stock movement" });
  await drawer.getByLabel("Material").selectOption(String(site.materialId));
  await drawer.getByLabel("Type").selectOption("out");
  await drawer.getByLabel("Project (for stock-out)").selectOption(String(site.projectId));
  await drawer.getByLabel("Quantity").fill("20");
  await drawer.getByRole("button", { name: "Record movement" }).click();
  await expect(drawer.getByText(/Insufficient stock/)).toBeVisible();
  await expect(balanceRow.getByRole("cell", { name: "10", exact: true })).toBeVisible();

  await drawer.getByLabel("Quantity").fill("7");
  await drawer.getByRole("button", { name: "Record movement" }).click();
  await expect(drawer).toBeHidden();
  await expect(balanceRow.getByRole("cell", { name: "3", exact: true })).toBeVisible();
  await expect(balanceRow.getByText("Low stock")).toBeVisible();
  const movement = page.getByRole("row").filter({ hasText: /Stock Out/i });
  await expect(movement.getByRole("cell", { name: site.materialName })).toBeVisible();
  await expect(movement.getByRole("cell", { name: "7", exact: true })).toBeVisible();
});
