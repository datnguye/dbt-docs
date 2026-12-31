import { expect, test } from "@playwright/test";
import { LARGE_PORT } from "../../playwright.config";

// The same SPA against a 570-model dbt 2.0 project (docs/tuva-demo.yml).
test.use({ baseURL: `http://127.0.0.1:${LARGE_PORT}/latest/` });

const HUB = "model.the_tuva_project.core__medical_claim";

test("schemas start collapsed and the open node's schema expands", async ({ page }) => {
  await page.goto("index.html");
  await expect(page.locator(".nav-schema").first()).toBeVisible();
  await expect(page.locator(".nav-schema[open]")).toHaveCount(0);
  await page.goto(`index.html#/node/${HUB}`);
  await expect(page.locator(`#sidebar [data-node="${HUB}"]`)).toBeInViewport();
});

test("the ERD shows related tables only, and #/erd scrolls to it", async ({ page }) => {
  await page.goto("index.html#/erd");
  await expect(page.locator(".dbd-erd-note")).toContainText("without relationships are hidden");
  await expect(page.locator(".react-flow__node").first()).toBeInViewport();
  await expect.poll(() => page.locator("#app").evaluate((el) => el.scrollTop)).toBeGreaterThan(100);
});

test("a hub node's DAG opens centered on a legible focus", async ({ page }) => {
  await page.goto(`index.html#/dag?focus=${HUB}`);
  const focus = page.locator(`.react-flow__node[data-id="${HUB}"]`);
  await expect(focus).toBeInViewport();
  await expect.poll(async () => (await focus.boundingBox())?.height ?? 0).toBeGreaterThan(12);
});

test("long health lists are capped until asked for", async ({ page }) => {
  await page.goto("index.html#/health");
  const rule = page.locator(".health-rule").first();
  await expect(rule.locator("tbody tr")).toHaveCount(20);
  await rule.locator(".show-more").click();
  expect(await rule.locator("tbody tr").count()).toBeGreaterThan(20);
  await expect(rule.locator(".show-more")).toHaveCount(0);
});

test("the columns table fits and caps its lineage chips", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`index.html#/node/${HUB}`);
  const table = page.locator("#node-sec-columns table");
  await expect(table).toBeVisible();
  expect(await table.evaluate((t) => t.scrollWidth <= t.parentElement!.clientWidth)).toBe(true);
  const capped = table.locator("tr[data-col]", { has: page.locator(".show-more") }).first();
  const row = table.locator(`tr[data-col="${await capped.getAttribute("data-col")}"]`);
  const chips = row.locator("td").last().locator(".up-chip");
  await expect(chips).toHaveCount(5);
  await row.locator("td").last().locator(".show-more").click();
  expect(await chips.count()).toBeGreaterThan(5);
});

test("a far-reaching column's trace is cut to the nearest models and says so", async ({ page }) => {
  await page.goto("index.html#/column/model.the_tuva_project.input_layer__medical_claim?col=data_source");
  await expect(page.locator(".dbd-col-note")).toContainText(/Showing the nearest \d+ models; \d+ more/);
  expect(await page.locator(".dbd-col-card").count()).toBeLessThanOrEqual(60);
  await expect(page.locator('.dbd-col-row a[aria-current="true"]')).toBeInViewport();
});
