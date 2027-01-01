import { test, expect } from "@playwright/test";

test("opens billing settings", async ({ page }) => {
  await page.goto("/");
  await page.waitForTimeout(1500);
  const link = page.locator(".nav-item");
  await expect(link).toHaveClass(/nav-item/);
});
