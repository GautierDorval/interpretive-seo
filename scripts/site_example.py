"""Static fictional offer, plus the inputs for a user-triggered local correspondence check."""

import json
from html import escape


def annotated_excerpt(lang, case, demo_url):
    def t(en, fr):
        return fr if lang == "fr" else en

    terms = {row["id"]: row["value"] for row in case["assertions"]}
    limit = terms["offer.scope.pages"]
    language = {"fr": t("in French", "en français"), "en": t("in English", "en anglais")}[terms["offer.scope.language"]]
    production = terms["offer.includes.production"]
    fragments = [
        ("offer.scope.pages", t(f"up to {limit} pages", f"jusqu’à {limit} pages"),
         t("Page limit", "Limite de pages"),
         t("This is the maximum. Quoting the number as a fixed quantity changes what the review promises.",
           "Il s’agit d’un plafond. Présenter ce nombre comme une quantité fixe change la promesse de l’offre.")),
        ("offer.scope.language", language, t("Document language", "Langue des documents"),
         t("The language qualifies the pages being reviewed. Removing it makes the offer appear to cover other languages.",
           "La langue précise quelles pages peuvent être examinées. L’omettre laisse croire que l’offre couvre d’autres langues.")),
        ("offer.includes.production",
         t("Deployment is included", "Le déploiement est inclus") if production else t("Deployment is excluded", "Le déploiement est exclu"),
         t("Scope of work", "Portée du mandat"),
         t("The offer includes making changes to the live site.", "L’offre comprend les changements sur le site en production.") if production else
         t("The team delivers a report. Publishing the changes goes beyond the work described in the offer.",
           "L’équipe remet un rapport. Publier les corrections dépasse le travail décrit dans l’offre.")),
    ]
    links = []
    notes = []
    for key, fragment, title, explanation in fragments:
        proof = f"{demo_url}#claim-{key}"
        links.append(f'<a href="{proof}" data-fragment="{key}">{escape(fragment)}</a>')
        notes.append(
            f'<div class="scope-note" data-note="{key}"><h3>{title}</h3><p>{explanation}</p>'
            f'<a href="{proof}">{t("Read the source field", "Lire le champ source")}</a></div>'
        )
    return (
        '<section class="specimen" aria-labelledby="specimen-heading">'
        f'<div class="spec-head"><p class="meta">{t("Catalog Studio · Fictional example", "Atelier catalogue · Exemple fictif")}</p>'
        f'<h2 id="specimen-heading">{t("Read an offer closely", "Lire une offre de près")}</h2></div>'
        f'<p class="excerpt">{t("We review", "Nous examinons")} {links[0]} {links[1]}. {links[2]}.</p>'
        f'<p class="fragment-hint" hidden>{t("Select a passage to examine its scope.", "Sélectionnez un passage pour en examiner la portée.")}</p>'
        f'<div class="scope-notes" id="scope-notes" aria-live="polite" aria-atomic="true">{"".join(notes)}</div>'
        f'<a class="workshop-link" href="{demo_url}#{t("workshop", "atelier")}">{t("Try a request", "Tester une demande")} <span aria-hidden="true">→</span></a></section>'
    )


def workshop_outline(lang):
    if lang == "fr":
        return [("offer", "Fiche de l’offre"), ("atelier", "Tester une demande"),
                ("assertions", "Affirmations déclarées"), ("correspondence", "Contrôle local"),
                ("observed", "Réponse observée")]
    return [("offer", "Offer details"), ("workshop", "Try a request"),
            ("assertions", "Declared assertions"), ("correspondence", "Local check"),
            ("observed", "Observed response")]


def request_workshop(lang, fields):
    def t(en, fr):
        return fr if lang == "fr" else en

    limit = fields["offer.scope.pages"]["value"]
    changes = json.dumps(fields["offer.includes.production"]["value"])
    report = json.dumps("report" in fields["offer.deliverables"]["value"])
    return (
        f'<section class="workshop" id="{t("workshop", "atelier")}"><h2>{t("Try a request", "Tester une demande")}</h2>'
        f'<p>{t("Compare the requested page count and deliverable with the fictional offer. The language and access requirements still apply.", "Comparez le nombre de pages et le travail demandé avec l’offre fictive. Les conditions de langue et d’accès s’appliquent aussi.")}</p>'
        f'<div id="request-controls" data-limit="{limit}" data-production="{changes}" data-report="{report}" hidden>'
        f'<div class="request-fields"><div><label for="request-pages">{t("Pages requested", "Pages demandées")}</label>'
        f'<input id="request-pages" type="number" inputmode="numeric" min="1" step="1" required value="{limit}"></div>'
        f'<div><label for="request-action">{t("Requested work", "Travail demandé")}</label><select id="request-action">'
        f'<option value="report">{t("Review and report", "Diagnostic et rapport")}</option>'
        f'<option value="production">{t("Review and deployment", "Diagnostic et déploiement")}</option></select></div></div>'
        '<output for="request-pages request-action" class="request-result" aria-live="polite"></output></div>'
        f'<noscript><p>{t("Enable JavaScript to try different requests, or inspect the source fields below.", "Activez JavaScript pour essayer différentes demandes, ou consultez les champs sources ci-dessous.")}</p></noscript>'
        f'<p class="workshop-sources">{t("Source fields", "Champs sources")} · '
        f'<a href="#claim-offer.scope.pages">{t("Page limit", "Plafond de pages")}</a> · '
        f'<a href="#claim-offer.deliverables">{t("Deliverables", "Livrables")}</a> · '
        f'<a href="#claim-offer.includes.production">{t("Deployment", "Déploiement")}</a></p></section>'
    )


def demonstration(lang, case):
    def t(en, fr):
        return fr if lang == "fr" else en

    states = {
        "supported": t("Supported", "Étayé"),
        "contradicted": t("Contradicted", "Contredit"),
        "unknown": t("Unknown", "Inconnu"),
        "not-applicable": t("Not applicable", "Sans objet"),
    }
    values = {
        "fr": t("French", "Français"),
        "report": t("Report", "Rapport"),
        "correction-map": t("Correction map", "Carte des corrections"),
    }

    def display(value):
        if value is True:
            return t("Required", "Requis")
        if value is False:
            return t("Excluded", "Exclu")
        if value is None:
            return t("No applicable value", "Aucune valeur applicable")
        if isinstance(value, list):
            return ", ".join(values[x] for x in value)
        return values.get(value, str(value))

    fields = {a["id"]: a for a in case["assertions"]}
    limit = fields["offer.scope.pages"]["value"]
    language = display(fields["offer.scope.language"]["value"])
    supplied = display(fields["offer.deliverables"]["value"])
    rows = []
    for a in fields.values():
        encoded = escape(
            json.dumps(a["value"], ensure_ascii=False, separators=(",", ":")),
            quote=True,
        )
        rows.append(
            f'<tr id="claim-{a["id"]}"><th scope="row">{escape(a[lang])}</th>'
            f'<td data-assertion="{a["id"]}" data-value="{encoded}">{escape(states[a["status"]] if a["value"] is None else display(a["value"]))}</td>'
            f"<td>{states[a['status']]}</td></tr>"
        )
    offer_name = t(
        "Catalog Studio · Documentary review",
        "Atelier catalogue · Diagnostic documentaire",
    )
    sheet = (
        f'<section class="offer" id="offer"><h2>{offer_name}</h2>'
        f"<p>{t('For editors of digital catalogs with access to current pages and specifications.', 'Pour les équipes de rédaction qui donnent accès aux pages et aux fiches en vigueur de leur catalogue numérique.')}</p>"
        f"<dl><dt>{t('Maximum pages', 'Maximum de pages')}</dt><dd>{limit}</dd>"
        f"<dt>{t('Language', 'Langue')}</dt><dd>{language}</dd><dt>{t('Included', 'Livrables')}</dt><dd>{supplied}</dd></dl>"
        f"<p>{t('Translation, development and changes in production are excluded. No ranking is promised.', 'La traduction, le développement et les modifications en production sont exclus. Aucun classement n’est promis.')}</p>"
        f"<details><summary>{t('What would an enquiry need?', 'Quoi préciser dans une demande de renseignements ?')}</summary>"
        f"<p>{t('Specify the number of pages, their language and which current documents can be shared. This fictional example accepts no submissions.', 'Précisez le nombre de pages, leur langue et les documents à jour disponibles. Ce cas fictif ne recueille aucune demande.')}</p></details></section>"
    )
    scopes = [
        (
            "technical",
            t("Technical view", "Vue technique"),
            t(
                "Read the initial HTML and follow the link to the public case record. A local response establishes availability. Indexing would require separate evidence.",
                "Lisez le HTML initial et suivez le lien vers le registre du cas. Une réponse locale établit sa disponibilité. L’indexation demande une preuve distincte.",
            ),
        ),
        (
            "documentary",
            t("Documentary view", "Vue documentaire"),
            t(
                "The provider, offer and editorial record have separate identities. Read the cap together with access, language and exclusions. An omitted condition changes the offer.",
                "Le fournisseur, l’offre et la fiche ont des identités distinctes. Lisez le plafond avec l’accès, la langue et les exclusions. Omettre une condition change la portée de l’offre.",
            ),
        ),
        (
            "dual-web",
            t("Dual Web view", "Vue Dual Web"),
            t(
                "Compare a visible value with the versioned assertion record and the structured example. Their correspondence is testable here. Consumption by another system remains unknown.",
                "Comparez une valeur visible avec le registre versionné et l’exemple structuré. Leur correspondance se vérifie ici. Leur consommation par un autre système demeure inconnue.",
            ),
        ),
        (
            "governance",
            t("Governance view", "Vue gouvernance"),
            t(
                "Declared rule: a request to deploy exceeds the scope of this review. Follow the exclusion back to the offer. A third-party response would require its own observation.",
                "Règle déclarée. Une demande de déploiement dépasse la portée de ce diagnostic. Remontez de l’exclusion à la fiche. Une réponse d’un tiers demanderait sa propre observation.",
            ),
        ),
    ]
    views = "".join(
        f'<details class="view" id="view-{key}"><summary>{label}</summary><p>{body}</p>'
        f'<a href="#claim-offer.includes.production">{t("Trace the production exclusion", "Suivre l’exclusion de production")}</a></details>'
        for key, label, body in scopes
    )
    sample = {
        "@context": "https://schema.org",
        "@type": "Offer",
        "@id": case["id"],
        "name": offer_name,
        "seller": {"@type": "Organization", "@id": case["organization"]},
        "itemOffered": {
            "@type": "Service",
            "provider": {"@id": case["organization"]},
            "termsOfService": t(f"Maximum of {limit} pages", f"Maximum de {limit} pages"),
        },
        "description": t(
            f"Fictional review of up to {limit} pages in French. Production changes excluded.",
            f"Diagnostic fictif de {limit} pages au maximum en français. Modifications en production exclues.",
        ),
    }
    table = (
        f"<section id='assertions'><h2>{t('Declared assertions', 'Affirmations déclarées')}</h2><p>{escape(case['editor'][lang])} · {case['version']}</p>"
        f"<table><thead><tr><th>{t('Assertion', 'Affirmation')}</th><th>{t('Value', 'Valeur')}</th>"
        f"<th>{t('Evidence status', 'Statut de preuve')}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section>"
    )
    check = (
        f"<section id='correspondence'><h2>{t('Local correspondence check', 'Contrôle local de correspondance')}</h2>"
        f"<p>{t('The browser checks the table labels, visible values, statuses and typed attributes against the case record. It also compares the offer and provider identifiers and the page limit in the displayed markup.', 'Le navigateur vérifie les libellés, les valeurs affichées, les statuts et les attributs typés du tableau à partir du registre. Il compare aussi les identifiants de l’offre et du fournisseur et la limite de pages dans le balisage affiché.')}</p>"
        f'<button type="button" hidden id="check-case">{t("Run the local check", "Exécuter le contrôle local")}</button>'
        f'<p role="status" id="check-result">{t("Not yet executed.", "Contrôle non exécuté.")}</p>'
        f'<a href="/catalog-example.json">{t("Fictional case record (JSON)", "Registre du cas fictif (JSON)")}</a> · '
        f'<a href="/assets/site.js">{t("Check implementation", "Code du contrôle")}</a></section>'
        f"<section id='observed'><h2>{t('Observed response', 'Réponse observée')}</h2><p>{t('No third-party response was collected for this case. The interpretation below is a teaching illustration.', 'Aucune réponse de tiers n’a été recueillie pour ce cas. L’interprétation ci-dessous est une illustration pédagogique.')}</p>"
        f"<details><summary>{t('Teaching illustration: can you deploy the changes?', 'Illustration pédagogique : pouvez-vous déployer les corrections ?')}</summary>"
        f"<p>{t('The report identifies corrections. Implementing or deploying them falls outside the fictional offer.', 'Le rapport identifie les corrections. Les réaliser ou les déployer dépasse la portée de l’offre fictive.')}</p></details></section>"
    )
    code = (
        f"<details><summary>{t('Fictional Offer markup, shown as code', 'Balisage de l’offre fictive, présenté comme exemple de code')}</summary>"
        f"<pre><code id='offer-example'>{escape(json.dumps(sample, ensure_ascii=False, indent=2))}</code></pre></details>"
    )
    return sheet + request_workshop(lang, fields) + views + table + code + check
