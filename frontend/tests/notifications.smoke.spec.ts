import { expect, test } from "@playwright/test";

test("notification smoke page shows an in-app notification", async ({ page }) => {
  test.setTimeout(60_000);

  await page.goto("/smoke/notifications", { waitUntil: "domcontentloaded", timeout: 60_000 });

  await expect(page.getByRole("heading", { name: "Notification Smoke Test" })).toBeVisible();

  const triggerButton = page.getByRole("button", { name: "Trigger notification" });
  await expect(triggerButton).toBeVisible();

  await triggerButton.click();

  await expect(page.getByText("Notification delivered successfully.")).toBeVisible({ timeout: 15_000 });
});
