"""Static fictional offer, plus the inputs for a user-triggered local correspondence check."""

import json
from html import escape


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
        f'<section class="offer"><h2>{offer_name}</h2>'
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
        f"<section><h2>{t('Declared assertions', 'Affirmations déclarées')}</h2><p>{escape(case['editor'][lang])} · {case['version']}</p>"
        f"<table><thead><tr><th>{t('Assertion', 'Affirmation')}</th><th>{t('Value', 'Valeur')}</th>"
        f"<th>{t('Evidence status', 'Statut de preuve')}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section>"
    )
    check = (
        f"<section><h2>{t('Local correspondence check', 'Contrôle local de correspondance')}</h2>"
        f"<p>{t('The browser checks the table labels, visible values, statuses and typed attributes against the case record. It also compares the offer and provider identifiers and the page limit in the displayed markup.', 'Le navigateur vérifie les libellés, les valeurs affichées, les statuts et les attributs typés du tableau à partir du registre. Il compare aussi les identifiants de l’offre et du fournisseur et la limite de pages dans le balisage affiché.')}</p>"
        f'<button type="button" hidden id="check-case">{t("Run the local check", "Exécuter le contrôle local")}</button>'
        f'<p role="status" id="check-result">{t("Not yet executed.", "Contrôle non exécuté.")}</p>'
        f'<a href="/catalog-example.json">{t("Fictional case record (JSON)", "Registre du cas fictif (JSON)")}</a> · '
        f'<a href="/assets/site.js">{t("Check implementation", "Code du contrôle")}</a></section>'
        f"<section><h2>{t('Observed response', 'Réponse observée')}</h2><p>{t('No third-party response was collected for this case. The interpretation below is a teaching illustration.', 'Aucune réponse de tiers n’a été recueillie pour ce cas. L’interprétation ci-dessous est une illustration pédagogique.')}</p>"
        f"<details><summary>{t('Teaching illustration: can you deploy the changes?', 'Illustration pédagogique : pouvez-vous déployer les corrections ?')}</summary>"
        f"<p>{t('The report identifies corrections. Implementing or deploying them falls outside the fictional offer.', 'Le rapport identifie les corrections. Les réaliser ou les déployer dépasse la portée de l’offre fictive.')}</p></details></section>"
    )
    code = (
        f"<details><summary>{t('Fictional Offer markup, shown as code', 'Balisage de l’offre fictive, présenté comme exemple de code')}</summary>"
        f"<pre><code id='offer-example'>{escape(json.dumps(sample, ensure_ascii=False, indent=2))}</code></pre></details>"
    )
    return sheet + views + table + code + check
