import { expect, test } from "./fixtures.js";

test("BUD-E: overspend is blocked until confirmed and creates exactly one expense", async ({ page, site, signIn }) => {
  await signIn(site.financeEmail);
  await page.goto(`/expenses?project=${site.projectId}`);
  const description = "Fixture scaffolding hire";
  await expect(page.getByText("No expenses", { exact: true })).toBeVisible();
  await page.getByLabel("Amount (ETB) *", { exact: true }).fill("1100");
  await page.getByLabel("Date *", { exact: true }).fill(site.date);
  await page.getByLabel("Description").fill(description);
  await page.getByRole("button", { name: "Record expense" }).click();

  await expect(page.getByText(/Record it anyway\?/)).toBeVisible();
  await expect(page.getByText("No expenses", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Record anyway" }).click();
  const expense = page.getByRole("row").filter({ hasText: description });
  await expect(expense).toHaveCount(1);
  await page.reload();
  await expect(expense).toHaveCount(1);
});
