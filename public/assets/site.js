(() => {
  "use strict";
  const french = document.documentElement.lang.startsWith("fr");
  const label = (en, fr) => (french ? fr : en);
  const normalize = (value) =>
    value.normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase();

  const excerpt = document.querySelector(".specimen");
  if (excerpt) {
    const notes = Array.from(excerpt.querySelectorAll("[data-note]"));
    const controls = Array.from(excerpt.querySelectorAll("[data-fragment]"), (link) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "fragment";
      button.textContent = link.textContent;
      button.dataset.fragment = link.dataset.fragment;
      button.setAttribute("aria-controls", "scope-notes");
      link.replaceWith(button);
      return button;
    });
    function selectFragment(key) {
      for (const note of notes) note.hidden = note.dataset.note !== key;
      for (const control of controls)
        control.setAttribute("aria-pressed", String(control.dataset.fragment === key));
    }
    for (const control of controls)
      control.addEventListener("click", () => selectFragment(control.dataset.fragment));
    selectFragment(controls[0].dataset.fragment);
    excerpt.querySelector(".fragment-hint").hidden = false;
  }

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

  const check = document.querySelector("#check-case");
  if (check) {
    const result = document.querySelector("#check-result");
    check.hidden = false;
    check.addEventListener("click", async () => {
      check.disabled = true;
      result.textContent = label(
        "Reading the case record…",
        "Lecture du registre…",
      );
      try {
        const response = await fetch("/catalog-example.json", {
          cache: "no-cache",
        });
        if (!response.ok) throw new Error(String(response.status));
        const record = await response.json();
        const cells = Array.from(document.querySelectorAll("[data-assertion]"));
        const byId = new Map(cells.map((cell) => [cell.dataset.assertion, cell]));
        const ids = new Set(record.assertions.map((row) => row.id));
        const states = {
          supported: label("Supported", "Étayé"),
          contradicted: label("Contradicted", "Contredit"),
          unknown: label("Unknown", "Inconnu"),
          "not-applicable": label("Not applicable", "Sans objet"),
        };
        const labels = {
          fr: label("French", "Français"),
          record: label("Record", "Notice"),
          "field-notebooks": label("Field notebooks", "Carnets de terrain"),
        };
        function visibleValue(value, status) {
          if (value === null) return states[status];
          if (typeof value === "boolean")
            return value ? label("Yes", "Oui") : label("No", "Non");
          return labels[value] ?? String(value);
        }
        function matchesRow(row) {
          const cell = byId.get(row.id);
          return cell &&
            cell.previousElementSibling?.textContent === row[french ? "fr" : "en"] &&
            cell.textContent === visibleValue(row.value, row.status) &&
            cell.nextElementSibling?.textContent === states[row.status] &&
            JSON.stringify(JSON.parse(cell.dataset.value)) === JSON.stringify(row.value);
        }
        const inventory = JSON.parse(document.querySelector("#inventory-example").textContent);
        const fields = new Map(record.assertions.map((row) => [row.id, row]));
        const count = fields.get("inventory.records");
        const match = record.fictional === true &&
          ids.size > 0 && ids.size === record.assertions.length &&
          cells.length === ids.size && byId.size === ids.size &&
          record.assertions.every(matchesRow) &&
          inventory["@type"] === "Dataset" && inventory["@id"] === record.id &&
          inventory.about?.["@type"] === "Collection" && inventory.about["@id"] === record.collection &&
          inventory.version === record.version && inventory.version === fields.get("inventory.edition")?.value &&
          inventory.inLanguage === fields.get("inventory.language")?.value &&
          inventory.mainEntity?.["@type"] === "ItemList" && Number.isInteger(count?.value) &&
          count.unit === "records" && count.qualifier === "exact" &&
          inventory.mainEntity.numberOfItems === count.value;
        result.textContent = match
          ? label(
              "Executed locally. Matching inventory fields: ",
              "Exécuté localement. Champs concordants : ",
            ) +
            ids.size +
            "/" +
            ids.size +
            "."
          : label(
              "Executed locally. The records disagree.",
              "Exécuté localement. Les représentations divergent.",
            );
      } catch {
        result.textContent = label(
          "Check incomplete. The case record or a value could not be read.",
          "Contrôle incomplet. Le registre ou une valeur est illisible.",
        );
      } finally {
        check.disabled = false;
      }
    });
  }
})();
