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
    ".woff2": "font/woff2",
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
      chromiumSandbox: true,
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
      for (const [route, about] of [
        ["/fr/", "a-propos/"], ["/fr/context/", "a-propos/"], ["/", "en/about/"], ["/context/", "en/about/"],
      ]) {
        await page.goto(origin + route);
        for (const host of ["gautierdorval.com", "pagup.com"])
          assert.equal(await page.locator('main a[href="https://' + host + '/' + about + '"]').isVisible(), true);
      }
      await page.goto(origin + "/fr/");
      await page.keyboard.press("Tab");
      assert.equal(await page.locator(":focus").getAttribute("href"), "#main");
      await page.keyboard.press("Enter");
      assert.equal(await page.locator(":focus").getAttribute("id"), "main");
      const fragments = page.locator(".excerpt button");
      assert.equal(await fragments.count(), 3);
      for (const fragment of await fragments.all()) {
        await fragment.focus();
        await page.keyboard.press("Enter");
        const key = await fragment.getAttribute("data-fragment");
        assert.equal(await fragment.getAttribute("aria-pressed"), "true");
        assert.equal(await page.locator(".scope-note:visible a").getAttribute("href"), "/fr/demonstrateur/#claim-" + key);
      }
      if (device === "mobile") {
        await page.locator(".mobile-nav summary").click();
        assert.equal(await page.locator(".mobile-nav [href='/fr/dual-web/']").isVisible(), true);
      }
      await page.keyboard.press("ControlOrMeta+k");
      await page.waitForURL(origin + "/fr/recherche/#query");
      assert.equal(await page.locator(":focus").getAttribute("id"), "query");
      await page.keyboard.type("GEO");
      assert.ok((await page.locator("#results li:visible").count()) > 0);
      await page.keyboard.press("ControlOrMeta+A");
      await page.keyboard.type("zxqxyz");
      assert.equal(await page.locator("#results li:visible").count(), 0);
      assert.equal(await page.locator("#empty-results").isVisible(), true);
      await page.goto(origin + "/fr/demonstrateur/");
      const readings = page.locator("#atelier details");
      assert.equal(await readings.count(), 3);
      const outcomes = ["Affirmation étayée", "Affirmation contredite", "Information manquante"];
      for (const [index, reading] of (await readings.all()).entries()) {
        await reading.locator("summary").focus();
        await page.keyboard.press("Enter");
        assert.equal(await reading.locator("strong").innerText(), outcomes[index]);
        const field = await reading.getAttribute("data-reading");
        assert.equal(await reading.locator("a").first().getAttribute("href"), "#claim-" + field);
      }
      await page.locator("#atelier").evaluate((section) => section.scrollIntoView());
      await page.screenshot({ path: path.join(destination, device + "-fr-exercice.png") });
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
        "#claim-inventory.records",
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
        .locator('[data-assertion="inventory.records"]')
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
      const englishReadings = page.locator("#workshop details");
      assert.equal(await englishReadings.count(), 3);
      await englishReadings.last().locator("summary").click();
      assert.equal(await englishReadings.last().locator("strong").innerText(), "Undocumented");
      await page.locator("#check-case").focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.querySelector("#check-result").textContent.includes("10/10"));
      const recordCount = page.locator('[data-assertion="inventory.records"]');
      await recordCount.evaluate((cell) => { cell.textContent = "31"; });
      await page.locator("#check-case").click();
      await page.waitForFunction(() => document.querySelector("#check-result").textContent.includes("disagree"));
      await recordCount.evaluate((cell) => { cell.textContent = "30"; });
      await page.locator("#inventory-example").evaluate((code) => {
        const inventory = JSON.parse(code.textContent);
        inventory.about["@id"] = "https://changed.example.test/";
        code.textContent = JSON.stringify(inventory);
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
    await page.goto(origin + "/fr/");
    assert.equal(await page.locator(".scope-note:visible").count(), 3);
    await page.locator(".excerpt a").nth(1).click();
    assert.equal(new URL(page.url()).pathname, "/fr/demonstrateur/");
    assert.equal(new URL(page.url()).hash, "#claim-inventory.language");
    const reading = page.locator("#atelier details").first();
    await reading.locator("summary").click();
    assert.equal(await reading.locator("strong").innerText(), "Affirmation étayée");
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
    for (const width of [320, 768, 1024]) {
      const narrow = await browser.newContext({ viewport: { width, height: 850 } });
      const page = await narrow.newPage();
      for (const route of ["/", "/fr/", "/demonstrator/", "/fr/demonstrateur/"]) {
        await page.goto(origin + route);
        await page.evaluate(() => document.fonts.ready);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, route + " at " + width);
      }
      await narrow.close();
    }
    fs.writeFileSync(
      path.join(destination, "browser-review.json"),
      JSON.stringify(
        {
          version: JSON.parse(fs.readFileSync(path.join(root, "version.json"))),
          browser: browser.version(),
          observations,
          interactions: [
            "keyboard skip",
            "three keyboard annotations and direct source links without JavaScript",
            "mobile contents and keyboard search shortcut",
            "three source-linked archival readings with and without JavaScript",
            "localized author and founder biographies",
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
