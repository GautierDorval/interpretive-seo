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

  const request = document.getElementById("request-controls");
  if (request) {
    const pages = request.querySelector("#request-pages");
    const action = request.querySelector("#request-action");
    const result = request.querySelector("output");
    const limit = Number(request.dataset.limit);
    function evaluateRequest() {
      const reasons = [];
      if (!pages.validity.valid || !Number.isSafeInteger(pages.valueAsNumber)) {
        result.dataset.state = "empty";
        result.textContent = label("Enter a positive whole number of pages.", "Saisissez un nombre entier de pages supérieur à zéro.");
        return;
      }
      if (pages.valueAsNumber > limit)
        reasons.push(label(`The limit is ${limit} pages.`, `Le plafond est de ${limit} pages.`));
      if (request.dataset.report !== "true")
        reasons.push(label("A report is outside the offer.", "Le rapport dépasse la portée de l’offre."));
      if (action.value === "production" && request.dataset.production !== "true")
        reasons.push(label("Deployment is excluded.", "Le déploiement est exclu."));
      result.dataset.state = reasons.length ? "outside" : "within";
      result.textContent = reasons.length
        ? label("Outside the stated scope. ", "Hors du périmètre déclaré. ") + reasons.join(" ")
        : label("The request meets both conditions tested here.", "La demande respecte les deux conditions testées ici.");
    }
    pages.addEventListener("input", evaluateRequest);
    action.addEventListener("change", evaluateRequest);
    evaluateRequest();
    request.hidden = false;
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
          report: label("Report", "Rapport"),
          "correction-map": label("Correction map", "Carte des corrections"),
        };
        function visibleValue(value, status) {
          if (value === null) return states[status];
          if (typeof value === "boolean")
            return value ? label("Required", "Requis") : label("Excluded", "Exclu");
          if (Array.isArray(value)) return value.map((key) => labels[key]).join(", ");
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
        const offer = JSON.parse(document.querySelector("#offer-example").textContent);
        const cap = record.assertions.find((row) => row.id === "offer.scope.pages");
        const service = offer.itemOffered;
        const match = record.fictional === true &&
          ids.size > 0 && ids.size === record.assertions.length &&
          cells.length === ids.size && byId.size === ids.size &&
          record.assertions.every(matchesRow) &&
          offer["@type"] === "Offer" && offer["@id"] === record.id &&
          offer.seller?.["@id"] === record.organization &&
          service?.["@type"] === "Service" && service.provider?.["@id"] === record.organization &&
          cap?.unit === "pages" && cap.qualifier === "maximum" &&
          service.termsOfService === label("Maximum of " + cap.value + " pages", "Maximum de " + cap.value + " pages");
        result.textContent = match
          ? label(
              "Executed locally. Matching assertions and Offer fields. Assertions: ",
              "Exécuté localement. Concordance du tableau et des champs de l’offre. Affirmations : ",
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
