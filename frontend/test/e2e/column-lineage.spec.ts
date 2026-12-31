import { expect, test } from "@playwright/test";

const ORDERS = "model.jaffle_shop.orders";

test("a column's trace opens from the columns table and shows both directions", async ({ page }) => {
  await page.goto(`index.html#/node/${ORDERS}`);
  await page.getByRole("link", { name: "Trace the lineage of order_total", exact: true }).click();
  await expect(page).toHaveURL(/#\/column\/model\.jaffle_shop\.orders\?col=order_total$/);
  const cards = page.locator(".dbd-col-card");
  await expect(cards.locator(".dbd-col-card-name")).toHaveText(["orders", "stg_orders", "customers"]);
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);
  await expect(page.locator('.dbd-col-row a[aria-current="true"]')).toHaveText("order_total");
});

test("clicking a column re-centers the trace, a model name opens its page", async ({ page }) => {
  await page.goto(`index.html#/column/${ORDERS}?col=order_total`);
  await page.locator(".dbd-col-row a", { hasText: "lifetime_spend" }).click();
  await expect(page.locator("h1")).toHaveText("Column lineage: customers.lifetime_spend");
  await expect(page.locator('.dbd-col-row a[aria-current="true"]')).toHaveText("lifetime_spend");
  await page.locator(".dbd-col-card-name", { hasText: "stg_orders" }).click();
  await expect(page).toHaveURL(/#\/node\/model\.jaffle_shop\.stg_orders$/);
});

test("a column without lineage says so", async ({ page }) => {
  await page.goto(`index.html#/column/${ORDERS}?col=nope`);
  await expect(page.locator(".dbd-graph-empty")).toContainText("No column lineage found");
});
