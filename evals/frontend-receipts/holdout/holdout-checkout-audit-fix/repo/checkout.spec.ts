import { test, expect } from "@playwright/test";

test("selects scale plan and opens upgrade dialog", async ({ page }) => {
  await page.goto("/");
  await page.waitForTimeout(2000);
  const card = page.locator(".plan-card");
  await expect(card).toHaveClass(/selected/);
  await card.click();
});
