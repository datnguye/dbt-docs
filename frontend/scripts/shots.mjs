// Screenshots both built demos into temp/shots/ and reports what a machine can judge:
// sideways scroll, console errors, unnamed controls. Run through `task frontend:shots`.
import { spawn } from "node:child_process";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { chromium } from "@playwright/test";

const ROOT = path.resolve(import.meta.dirname, "../..");
const OUT = path.join(ROOT, "temp/shots");
const WIDTHS = [390, 1024, 1440];
const THEMES = ["light", "dark"];
const DEMOS = [
  { name: "jaffle", config: "docs/site/dbdocs-demo.yml", port: 8791, node: "model.jaffle_shop.orders", column: "order_total" },
  { name: "tuva", config: "docs/site/tuva-demo.yml", port: 8792, node: "model.the_tuva_project.core__medical_claim", column: "data_source" },
];

const pagesOf = ({ node, column }) => ({
  overview: "#/",
  node: `#/node/${node}`,
  dag: `#/dag?focus=${node}`,
  column: `#/column/${node}?col=${column}`,
  health: "#/health",
  about: "#/about",
});

const problemsOn = () => {
  const app = document.getElementById("app");
  const wide = [document.documentElement, app].some((e) => e.scrollWidth > e.clientWidth + 1);
  const unnamed = [...document.querySelectorAll("button, a[href]")].filter(
    (e) => e.offsetParent && !(e.textContent.trim() || e.ariaLabel || e.title || e.querySelector("[alt]")),
  );
  return [...(wide ? ["scrolls sideways"] : []), ...unnamed.map((e) => `unnamed control: ${e.outerHTML.slice(0, 90)}`)];
};

async function shoot(browser, demo, theme, width) {
  const found = [];
  const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await context.addInitScript((value) => location.protocol === "http:" && localStorage.setItem("dbdocs-theme", value), theme);
  const page = await context.newPage();
  let view = "";
  page.on("console", (m) => m.type() === "error" && found.push(`${view}: ${m.text()}`));
  page.on("pageerror", (e) => found.push(`${view}: ${e.message}`));
  for (const [name, hash] of Object.entries(pagesOf(demo))) {
    view = `${demo.name}-${name}-${theme}-${width}`;
    await page.goto("about:blank");
    await page.goto(`http://127.0.0.1:${demo.port}/latest/index.html${hash}`);
    await page.locator("#app h1").first().waitFor();
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(OUT, `${view}.png`) });
    found.push(...(await page.evaluate(problemsOn)).map((p) => `${view}: ${p}`));
  }
  await context.close();
  return found;
}

await mkdir(OUT, { recursive: true });
const browser = await chromium.launch();
const servers = DEMOS.map(({ config, port }) =>
  spawn("uv", ["run", "dbdocs", "-c", config, "serve", "-p", String(port)], { cwd: ROOT, stdio: "ignore" }),
);
try {
  await new Promise((resolve) => setTimeout(resolve, 2500));
  const found = [];
  for (const theme of THEMES) {
    const runs = DEMOS.flatMap((demo) => WIDTHS.map((width) => shoot(browser, demo, theme, width)));
    found.push(...(await Promise.all(runs)).flat());
  }
  console.log(found.length ? found.join("\n") : "0 problems");
  process.exitCode = found.length ? 1 : 0;
} finally {
  await browser.close();
  servers.forEach((server) => server.kill());
}
