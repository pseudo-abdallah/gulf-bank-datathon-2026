/** Offline browser checks. Pass --screenshots to refresh the README images. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");

const root = path.resolve(__dirname, "..");
const target = pathToFileURL(path.join(root, "dashboard", "index.html")).href;
const captures = process.argv.includes("--screenshots");

async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true });
  try {
    const page = await browser.newPage({ reducedMotion: "reduce" });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    page.on("request", (r) => {
      if (!r.url().startsWith("file:")) errors.push(r.url());
    });
    page.setDefaultTimeout(6000);
    for (const width of [1440, 390, 768, 320]) {
      await page.setViewportSize({ width, height: 1024 });
      await page.goto(target + "#overview");
      await page.waitForSelector("#overview-pd svg");
      for (const name of ["overview", "credit", "fraud"]) {
        await page.locator("#t-" + name).click();
        const panel = page.locator("#panel-" + name);
        await panel.waitFor();
        await page.waitForTimeout(160);
        assert.doesNotMatch(await panel.innerText(), /undefined|NaN|Infinity/);
        if (captures && width === 1440) {
          const folder = path.join(root, "docs", "images");
          fs.mkdirSync(folder, { recursive: true });
          await page.mouse.move(0, 0);
          await page.screenshot({ path: path.join(folder, name + ".png") });
        }
        assert.ok(
          await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
          "Unexpected horizontal scroll on " + name + " at " + width,
        );
        if (name === "overview") {
          assert.match((await panel.innerText()).replace(/\s+/g, " "), /Best Robust Model Award/);
          for (const text of ["0.659", "0.610", "0.970", "0.889", "56.9"]) {
            assert.ok((await panel.innerText()).includes(text));
          }
        } else {
          const n = panel.locator('[data-k="n"]');
          const before = await n.innerText();
          await panel.locator('button[data-p="0.01"]').click();
          assert.notEqual(await n.innerText(), before);
          await panel.locator('button[data-p="0.1"]').click();
          if (name === "fraud") {
            for (const index of [0, 2, 1]) {
              await page.locator("#f-pick button").nth(index).click();
              assert.equal(
                await page.locator("#f-pick [aria-pressed=true]").getAttribute("data-i"),
                String(index),
              );
            }
          }
        }
        for (const button of await panel.locator("button[data-table]").all()) {
          await button.click();
          assert.equal(await button.innerText(), "Chart");
          assert.ok((await panel.locator(".chart table").count()) > 0);
          await button.click();
        }
        await page.locator("#btn-theme").click();
        assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
        await page.locator("#btn-theme").click();
      }
      await page.locator("#t-fraud").press("ArrowRight");
      await page.locator("#panel-overview").waitFor();
      console.log("Passed controls, chart tables, theme, keyboard, layout at", width);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
