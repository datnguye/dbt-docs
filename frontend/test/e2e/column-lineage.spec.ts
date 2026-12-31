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

test("a link to a model that is gone shows the whole overview", async ({ page }) => {
  await page.goto("index.html#/column/nope?col=x");
  await expect(page.locator("#erd-heading")).toBeVisible();
  await expect(page.locator("#app .content-foot")).toHaveCount(1);
});

test("the title of a link without a column has no trailing dot", async ({ page }) => {
  await page.goto(`index.html#/column/${ORDERS}`);
  await expect(page.locator("h1")).toHaveText("Column lineage: orders");
});

test("the traced column is readable in the dark theme", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("dbdocs-theme", "dark"));
  await page.goto(`index.html#/column/${ORDERS}?col=order_total`);
  const contrast = await page.locator('.dbd-col-row a[aria-current="true"]').evaluate((link) => {
    const luminance = (color: string) => {
      const [r, g, b] = color.match(/[\d.]+/g)!.map((v) => Number(v) / 255)
        .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const style = getComputedStyle(link);
    const [dark, light] = [luminance(style.color), luminance(style.backgroundColor)].sort((a, b) => a - b);
    return (light + 0.05) / (dark + 0.05);
  });
  expect(contrast).toBeGreaterThanOrEqual(4.5);
});
