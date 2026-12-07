import { expect, test } from "./fixtures.js";

test("PRJ-E: a site engineer records progress that survives a reload", async ({ page, site, signIn }) => {
  await signIn(site.engineerEmail);
  await page.goto(`/projects/${site.projectId}?tab=progress`);
  await page.getByLabel("Report date").fill(site.date);
  await page.getByLabel("% complete").fill("40");
  await page.getByLabel("Narrative").fill("Foundation forms placed");
  await page.getByRole("button", { name: "Record", exact: true }).click();

  await expect(page.getByText("Foundation forms placed")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Foundation forms placed")).toBeVisible();
  await expect(page.getByText("40.00%", { exact: true })).toHaveCount(2);
});
