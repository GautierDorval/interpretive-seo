(() => {
  "use strict";
  const french = document.documentElement.lang.startsWith("fr");
  const label = (en, fr) => (french ? fr : en);
  const normalize = (value) =>
    value.normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase();

  const toc = document.querySelector(".toc");
  if (toc && window.matchMedia("(min-width: 65.01rem)").matches)
    toc.open = true;

  const query = document.querySelector("#query");
  const searchLink = document.querySelector(".search-link");
  if (searchLink) {
    const shortcut = document.createElement("kbd");
    shortcut.textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘ K" : "Ctrl K";
    shortcut.setAttribute("aria-hidden", "true");
    searchLink.append(shortcut);
    document.addEventListener("keydown", (event) => {
      if (!(event.ctrlKey || event.metaKey) || event.altKey || event.shiftKey || event.key.toLowerCase() !== "k") return;
      event.preventDefault();
      if (query) query.focus();
      else location.assign(searchLink.href + "#query");
    });
  }
  if (query) {
    const results = Array.from(
      document.querySelectorAll("[data-search]"),
      (item) => ({
        item,
        text: normalize(item.dataset.search),
      }),
    );
    const status = document.querySelector("#result-count");
    const empty = document.querySelector("#empty-results");
    function filter() {
      const terms = normalize(query.value.trim()).split(/\s+/).filter(Boolean);
      let count = 0;
      for (const { item, text } of results) {
        item.hidden = !terms.every((term) => text.includes(term));
        if (!item.hidden) count += 1;
      }
      empty.hidden = count !== 0;
      status.textContent =
        count +
        label(
          count === 1 ? " matching document" : " matching documents",
          count > 1 ? " documents trouvés" : " document trouvé",
        );
    }
    query.value = new URLSearchParams(location.search).get("q") || "";
    query.addEventListener("input", filter);
    document.querySelector("[data-search-ui]").hidden = false;
    filter();
    if (location.hash === "#query") query.focus();
  }
})();
