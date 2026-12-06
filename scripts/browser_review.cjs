/* Usage: node scripts/browser_review.cjs <output directory>.
 * The visual harness uses the installed Playwright and Chromium browser.
 * It serves only public/, binds to loopback, and stops when the review ends.
 */
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");
const assert = require("node:assert/strict");
const { chromium } = require("playwright");

async function main() {
  const root = path.resolve(__dirname, "../public");
  const destination = process.argv[2];
  if (!destination || !fs.statSync(destination).isDirectory())
    throw new Error("Provide an existing evidence directory.");
  const types = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css",
    ".js": "text/javascript",
    ".png": "image/png",
    ".json": "application/json",
    ".svg": "image/svg+xml",
  };
  const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    const pathname = decodeURIComponent(url.pathname);
    const name = path.resolve(
      root,
      "." + pathname,
      pathname.endsWith("/") ? "index.html" : "",
    );
    if (
      !name.startsWith(root + path.sep) ||
      !fs.existsSync(name) ||
      !fs.statSync(name).isFile()
    ) {
      res.writeHead(404, { "Content-Type": "text/html; charset=utf-8" });
      return res.end(fs.readFileSync(path.join(root, "404.html")));
    }
    res.writeHead(200, {
      "Content-Type": types[path.extname(name)] || "text/plain",
    });
    fs.createReadStream(name).pipe(res);
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const origin = "http://127.0.0.1:" + server.address().port;
  let browser;
  const observations = [];
  try {
    browser = await chromium.launch({
      headless: true,
      executablePath:
        process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH || undefined,
    });
    const paths = JSON.parse(fs.readFileSync(path.join(root, "doctrine-index.json"), "utf8")).humanSurfaces;
    for (const [device, width, height] of [
      ["mobile", 390, 844],
      ["desktop", 1440, 1000],
    ]) {
      const context = await browser.newContext({
        viewport: { width, height },
        deviceScaleFactor: 1,
        isMobile: device === "mobile",
        hasTouch: device === "mobile",
        reducedMotion: "reduce",
      });
      await context.route("**/*", (route) =>
        new URL(route.request().url()).origin === origin
          ? route.continue()
          : route.abort(),
      );
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", (error) => errors.push(String(error)));
      for (const route of paths) {
        const response = await page.goto(origin + route);
        assert.equal(response.status(), 200, route);
        assert.equal(await page.evaluate(() => innerWidth), width, route);
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth,
        );
        assert.equal(overflow, false, route + " overflows at " + width);
        const slug =
          route.replace(/^\/|\/$/g, "").replaceAll("/", "-") || "home";
        await page.screenshot({
          path: path.join(destination, device + "-" + slug + ".png"),
          animations: "disabled",
        });
        observations.push({
          device,
          width,
          height,
          route,
          status: response.status(),
          overflow,
          title: await page.title(),
        });
      }
      await page.goto(origin + "/fr/");
      await page.keyboard.press("Tab");
      assert.equal(await page.locator(":focus").getAttribute("href"), "#main");
      await page.keyboard.press("Enter");
      assert.equal(await page.locator(":focus").getAttribute("id"), "main");
      await page.goto(origin + "/fr/recherche/");
      await page.locator("#query").focus();
      await page.keyboard.type("GEO");
      assert.ok((await page.locator("#results li:visible").count()) > 0);
      await page.keyboard.press("ControlOrMeta+A");
      await page.keyboard.type("zxqxyz");
      assert.equal(await page.locator("#results li:visible").count(), 0);
      assert.equal(await page.locator("#empty-results").isVisible(), true);
      await page.goto(origin + "/fr/demonstrateur/");
      await page.locator("#view-dual-web summary").focus();
      await page.keyboard.press("Enter");
      assert.equal(
        await page.locator("#view-dual-web").getAttribute("open"),
        "",
      );
      await page.locator("#view-dual-web a").focus();
      await page.keyboard.press("Enter");
      assert.equal(
        new URL(page.url()).hash,
        "#claim-offer.includes.production",
      );
      await page.locator("#check-case").focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() =>
        document.querySelector("#check-result").textContent.includes("10/10"),
      );
      await page.locator("#check-case").scrollIntoViewIfNeeded();
      await page.screenshot({
        path: path.join(destination, device + "-fr-controle.png"),
      });
      await page
        .locator('[data-assertion="offer.scope.pages"]')
        .evaluate((cell) => {
          cell.dataset.value = "31";
        });
      await page.locator("#check-case").click();
      await page.waitForFunction(() =>
        document
          .querySelector("#check-result")
          .textContent.includes("divergent"),
      );
      await page.goto(origin + "/demonstrator/");
      await page.locator("#check-case").focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.querySelector("#check-result").textContent.includes("10/10"));
      const cap = page.locator('[data-assertion="offer.scope.pages"]');
      await cap.evaluate((cell) => { cell.textContent = "31"; });
      await page.locator("#check-case").click();
      await page.waitForFunction(() => document.querySelector("#check-result").textContent.includes("disagree"));
      await cap.evaluate((cell) => { cell.textContent = "30"; });
      await page.locator("#offer-example").evaluate((code) => {
        const offer = JSON.parse(code.textContent);
        offer.seller["@id"] = "https://changed.example.test/";
        code.textContent = JSON.stringify(offer);
      });
      await page.locator("#check-case").click();
      await page.waitForFunction(() => document.querySelector("#check-result").textContent.includes("disagree"));
      await page.goto(origin + "/fr/demonstrateur/");
      await page.route("**/catalog-example.json", (route) =>
        route.fulfill({ status: 503, body: "Unavailable" }),
      );
      await page.locator("#check-case").click();
      await page.waitForFunction(() =>
        document
          .querySelector("#check-result")
          .textContent.includes("incomplet"),
      );
      assert.deepEqual(errors, []);
      await context.close();
    }
    const plain = await browser.newContext({
      javaScriptEnabled: false,
      viewport: { width: 360, height: 800 },
    });
    const page = await plain.newPage();
    await page.goto(origin + "/demonstrator/");
    assert.equal(await page.locator("[data-assertion]").count(), 10);
    assert.equal(await page.locator("#check-case").isVisible(), false);
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      ),
      false,
    );
    await page.goto(origin + "/search/");
    assert.ok((await page.locator("#results li:visible").count()) > 10);
    await plain.close();
    fs.writeFileSync(
      path.join(destination, "browser-review.json"),
      JSON.stringify(
        {
          version: JSON.parse(fs.readFileSync(path.join(root, "version.json"))),
          browser: browser.version(),
          observations,
          interactions: [
            "keyboard skip",
            "search success and empty",
            "case disclosure and claim link",
            "local check match, mismatch and unavailable",
            "narrow/no JavaScript",
          ],
        },
        null,
        2,
      ),
    );
    console.log(
      observations.length +
        " viewports, keyboard, fallback and three local check outcomes passed.",
    );
  } finally {
    if (browser) await browser.close();
    await new Promise((resolve) => server.close(resolve));
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
