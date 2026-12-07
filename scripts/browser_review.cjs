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
    const publicInventory = JSON.parse(fs.readFileSync(path.join(root, "doctrine-index.json"), "utf8"));
    const paths = publicInventory.humanSurfaces;
    const filePaths = ["/.well-known/ai-governance.json", ...publicInventory.machineSurfaces].sort();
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
      for (const [home, definition] of [["/fr/", "/fr/definition/"], ["/", "/definition/"]]) {
        await page.goto(origin + home);
        const quote = page.locator("main blockquote[cite]");
        assert.equal(await quote.getAttribute("cite"), definition);
        const wording = await quote.innerText();
        const rect = await quote.boundingBox();
        assert.ok(rect.y >= 0 && rect.y + rect.height <= height, "Definition visible on first screen at " + home);
        const chapters = await page.locator(".directory h3 a").evaluateAll(links => links.map(a => a.getAttribute("href")));
        assert.equal(chapters.length, 3);
        await page.locator(".definition-link").focus();
        await page.keyboard.press("Enter");
        await page.waitForURL(origin + definition);
        assert.equal(await page.locator("article .lead").innerText(), wording);
        for (const chapter of chapters) {
          assert.equal(new URL(chapter, origin).pathname, definition);
          const heading = page.locator(new URL(chapter, origin).hash);
          assert.equal(await heading.count(), 1);
          assert.equal(await heading.evaluate(el => el.tagName), "H2");
        }
        const [code, name] = home === "/fr/" ? ["EN", "English"] : ["FR", "Français"];
        const visibleName = device === "mobile" ? code : name;
        const languageLink = page.locator("#primary-nav").getByRole("link", { name: visibleName, exact: true });
        assert.equal(await languageLink.innerText(), visibleName);
        assert.equal(await languageLink.getAttribute("title"), name);
        await languageLink.click();
        assert.equal(new URL(page.url()).pathname, definition.startsWith("/fr/") ? "/definition/" : "/fr/definition/");
      }
      for (const [lang, lookup] of [["en", "/search/"], ["fr", "/fr/recherche/"]]) {
        const french = lang === "fr";
        const home = french ? "/fr/" : "/";
        const policy = french ? "/fr/politique-ia/" : "/ai-policy/";
        const translation = french ? "/ai-policy/" : "/fr/politique-ia/";
        const label = french ? "Politique IA" : "AI policy";
        await page.goto(origin + home);
        const footerLink = page.locator(".site-footer").getByRole("link", { name: label, exact: true });
        await footerLink.focus();
        await page.screenshot({path: path.join(destination, device + "-footer-" + lang + ".png")});
        await page.keyboard.press("Enter");
        await page.waitForURL(origin + policy);
        assert.equal(await page.getByRole("heading", {level: 1}).innerText(), label);
        const fileLinks = page.locator("main .resource-files a");
        assert.deepEqual((await fileLinks.locator("code:visible").allInnerTexts()).sort(), filePaths);
        for (const link of await fileLinks.all()) {
          assert.equal(await link.locator("code").innerText(), await link.getAttribute("href"));
        }
        const inventory = page.locator('main a[href="/doctrine-index.json"]');
        await inventory.evaluate(el => el.closest("section").scrollIntoView({block: "start"}));
        await page.screenshot({path: path.join(destination, device + "-policy-resources-" + lang + ".png")});
        await inventory.click();
        await page.waitForURL(origin + "/doctrine-index.json");
        const publicIndex = JSON.parse(await page.locator("body").innerText());
        assert.ok(publicIndex.humanSurfaces.includes(policy));
        await page.goBack();
        const qlayer = page.locator('main a[href="/qlayer.json"]');
        await qlayer.evaluate(el => el.closest("section").scrollIntoView({block: "start"}));
        await page.screenshot({path: path.join(destination, device + "-policy-rules-" + lang + ".png")});
        await qlayer.focus();
        await page.keyboard.press("Enter");
        await page.waitForURL(origin + "/qlayer.json");
        assert.ok(JSON.parse(await page.locator("body").innerText()).checks.includes("provenance"));
        await page.goBack();
        await page.locator(`#primary-nav a[href="${translation}"]`).click();
        await page.waitForURL(origin + translation);

        const pageRegistry = JSON.parse(fs.readFileSync(path.join(__dirname, "../content/pages/applications.json"), "utf8"));
        await page.goto(origin + pageRegistry[lang].route);
        const code = page.locator(".code-example pre").first();
        await code.focus();
        await code.scrollIntoViewIfNeeded();
        assert.equal(await code.evaluate(el => el === document.activeElement), true);
        await page.screenshot({path: path.join(destination, device + "-case-code-" + lang + ".png")});
        assert.equal(await page.locator(".code-example script").count(), 0);
        const comparison = JSON.parse(fs.readFileSync(path.join(__dirname, "../content/pages/comparison.json"), "utf8"));
        await page.goto(origin + comparison[lang].route);
        const table = page.locator(".table-scroll").first();
        await table.focus();
        await table.scrollIntoViewIfNeeded();
        await page.screenshot({path: path.join(destination, device + "-comparison-table-" + lang + ".png")});
        if (await table.evaluate(el => el.scrollWidth > el.clientWidth)) {
          await page.keyboard.press("ArrowRight");
          await page.waitForFunction(() => document.activeElement.scrollLeft > 0);
          assert.ok(await table.evaluate(el => el.scrollLeft > 0));
        }
        await page.goto(origin + lookup);
        const field = page.locator("#query");
        await field.fill("/qlayer.json");
        assert.equal(await page.locator(`#results li:visible a[href="${policy}"]`).count(), 1);
        await field.fill(lang === "fr" ? "admissibilité" : "eligibility");
        const matching = await page.locator("#results li:visible h2").allTextContents();
        assert.ok(matching.length > 0);
        if (lang === "fr") {
          await field.fill("admissibilite");
          assert.deepEqual(await page.locator("#results li:visible h2").allTextContents(), matching);
        }
        await field.fill("");
        assert.ok((await page.locator("#results li:visible").count()) > 10);
      }
      assert.deepEqual(errors, []);
      await context.close();
    }
    const plain = await browser.newContext({
      javaScriptEnabled: false,
      viewport: { width: 360, height: 800 },
    });
    const page = await plain.newPage();
    for (const [home, definition] of [["/fr/", "/fr/definition/"], ["/", "/definition/"]]) {
      await page.goto(origin + home);
      const wording = await page.locator("blockquote[cite]").innerText();
      await page.locator(".definition-link").click();
      assert.equal(new URL(page.url()).pathname, definition);
      assert.equal(await page.locator("article .lead").innerText(), wording);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
    }
    await page.goto(origin + "/search/");
    assert.ok((await page.locator("#results li:visible").count()) > 10);
    for (const lang of ["en", "fr"]) {
      const doc = JSON.parse(fs.readFileSync(path.join(__dirname, "../content/pages/applications.json"), "utf8"));
      await page.goto(origin + doc[lang].route);
      assert.equal(await page.locator("figure pre code").count(), 2);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
    }
    await plain.close();
    for (const width of [320, 720, 768, 1024]) {
      const narrow = await browser.newContext({ viewport: { width, height: 850 } });
      const page = await narrow.newPage();
      for (const route of paths) {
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
            "reference definition on the first screen in both languages",
            "keyboard path to the definition and localized language switch",
            "three component links to canonical sections",
            "mobile contents, keyboard search shortcut, results and no matches",
            "localized author and founder biographies",
            "keyboard path from both home footers to the AI policy and its translation",
            "AI policy link to the machine inventory and localized search result",
            "visible root-relative path for every file in both AI policy directories",
            "narrow/no JavaScript",
          ],
        },
        null,
        2,
      ),
    );
    console.log(
      observations.length +
        " viewports, definition reading, keyboard, search and no-JavaScript checks passed.",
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
