import { randomBytes } from "node:crypto";
import { expect, test as base } from "@playwright/test";
import { django } from "./django.js";

export const test = base.extend({
  site: async ({}, use) => {
    const namespace = `e2e-${randomBytes(6).toString("hex")}`;
    const site = JSON.parse(django(["seed_e2e", "--namespace", namespace], { capture: true }));
    await use(site);
  },
  signIn: async ({ page, site }, use) => {
    await use(async (email) => {
      await page.goto("/login");
      await page.getByLabel("Email").fill(email);
      await page.getByLabel("Password").fill(site.password);
      await page.getByRole("button", { name: "Sign in" }).click();
      await expect(page).toHaveURL(/\/dashboard$/);
    });
  },
});
export { expect };
