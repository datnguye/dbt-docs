// Browser walkthrough behind docs/site/assets/img/demo.gif — run via record-demo.sh.
// Usage: node demo.mjs <base-url> <video-dir>
// Prints the seconds of page-load lead-in for record-demo.sh to trim.
import { createRequire } from "node:module";

const require = createRequire(new URL("../../../../frontend/package.json", import.meta.url));
const { chromium } = require("@playwright/test");

const [baseUrl, videoDir] = process.argv.slice(2);
const size = { width: 1280, height: 720 };

const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: size,
  colorScheme: "dark",
  recordVideo: { dir: videoDir, size },
});
await context.addInitScript(() => localStorage.setItem("dbdocs-theme", "dark"));
const page = await context.newPage();
page.setDefaultTimeout(8000);
const recordingStarted = Date.now();
const pause = (ms) => page.waitForTimeout(ms);
let cursor = { x: 640, y: 400 };

async function addOverlay() {
  await page.addStyleTag({
    content: `
      #demo-cursor { position: fixed; z-index: 99999; left: 0; top: 0; width: 22px; height: 22px;
        margin: -11px 0 0 -11px; border-radius: 50%; pointer-events: none;
        background: rgba(255, 105, 74, .45); border: 2px solid #ff694a; }
      #demo-caption { position: fixed; z-index: 99998; left: 50%; bottom: 26px;
        transform: translateX(-50%); padding: 12px 26px; border-radius: 999px;
        pointer-events: none; white-space: nowrap; background: #16181d; color: #fff; border: 1px solid #ff694a;
        font: 600 23px/1.3 system-ui, sans-serif; box-shadow: 0 6px 24px rgba(0, 0, 0, .35); }`,
  });
  await page.evaluate(() => {
    for (const id of ["demo-cursor", "demo-caption"]) {
      document.body.append(Object.assign(document.createElement("div"), { id }));
    }
    document.addEventListener("mousemove", (event) => {
      document.getElementById("demo-cursor").style.transform =
        `translate(${event.clientX}px, ${event.clientY}px)`;
    });
  });
}

async function caption(text) {
  await page.locator("#demo-caption").evaluate((el, value) => (el.textContent = value), text);
}

async function moveTo(locator) {
  const box = await locator.boundingBox();
  const target = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  for (let step = 1; step <= 12; step += 1) {
    const eased = 1 - (1 - step / 12) ** 3;
    await page.mouse.move(
      cursor.x + (target.x - cursor.x) * eased,
      cursor.y + (target.y - cursor.y) * eased,
    );
    await pause(35);
  }
  cursor = target;
  await pause(250);
}

async function click(locator) {
  await moveTo(locator);
  await locator.click();
}

async function open(hash) {
  await page.evaluate((value) => (location.hash = value), hash);
}

await page.goto(`${baseUrl}/#/overview`);
await page.locator(".cards .card").first().waitFor();
await addOverlay();
await page.mouse.move(cursor.x, cursor.y);
await caption("Your dbt project, as a site you can actually browse");
const leadIn = (Date.now() - recordingStarted) / 1000;
await pause(2300);

await caption("Search names, columns, docs and SQL");
await click(page.locator("#search"));
await page.keyboard.type("order_total", { delay: 65 });
await pause(1300);
await click(page.locator('#search-results [href$="model.jaffle_shop.orders"]'));

await caption("What breaks if I change this column?");
const orderTotal = page.locator('tr[data-col="order_total"]');
await orderTotal.waitFor();
await orderTotal.evaluate((row) => row.scrollIntoView({ block: "center", behavior: "smooth" }));
await pause(1200);
const impact = orderTotal.locator("td").last().locator("a").first();
await moveTo(impact);
await pause(1100);
await click(impact);
await caption("Column-level lineage, one click at a time");
await page.locator('tr[data-col="lifetime_spend"]').waitFor();
await pause(2300);

await caption("Trace the whole neighborhood");
await open("#/dag?focus=model.jaffle_shop.customers");
await page.locator(".react-flow__node").first().waitFor();
await pause(700);
await click(page.locator(".react-flow__controls-zoomin"));
await click(page.locator(".react-flow__controls-zoomin"));
await pause(1800);

await caption("See how your tables relate");
await open("#/erd?erd_focus=model.jaffle_shop.orders");
await page.locator(".react-flow__node").first().waitFor();
await pause(2600);

await caption("Find missing tests, docs and structure");
await open("#/health");
await page.locator(".health-section").first().waitFor();
await pause(2300);

await open("#/overview");
await page.locator(".cards .card").first().waitFor();
await caption("pip install dbdocs  →  dbdocs generate");
await pause(2800);

await context.close();
await browser.close();
console.log(leadIn.toFixed(2));
