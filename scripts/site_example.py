"""Render a fictional archival inventory and its source-based reading exercises."""

import json
from html import escape


def localized(lang, en, fr):
    return fr if lang == "fr" else en


def assertions_by_id(case):
    return {row["id"]: row for row in case["assertions"]}


def annotated_excerpt(lang, case, demo_url):
    def t(en, fr):
        return localized(lang, en, fr)

    fields = assertions_by_id(case)
    count = fields["inventory.records"]["value"]
    language = {"fr": t("in French", "en français")}[fields["inventory.language"]["value"]]
    fragments = [
        ("inventory.records", t(f"{count} records", f"{count} notices"), t("What was counted?", "Qu’a-t-on compté ?"),
         t("Each record is an entry in the inventory. A single entry can describe several notebooks.",
           "Chaque notice est une entrée de l’inventaire. Une même notice peut décrire plusieurs carnets.")),
        ("inventory.language", language, t("What is written in French?", "Qu’est-ce qui est rédigé en français ?"),
         t("The inventory specifies the language used to describe the collection. The statement applies to its records.",
           "L’inventaire précise la langue employée pour décrire le fonds. L’affirmation porte sur les notices.")),
        ("collection.language", t("is unknown", "reste inconnue"), t("What can we infer about the originals?", "Que sait-on des originaux ?"),
         t("The inventory leaves the notebooks’ language unspecified. Answering the question would require a source about the originals.",
           "L’inventaire ne précise pas la langue des carnets. Pour répondre, il faudrait une source qui décrit les originaux.")),
    ]
    links, notes = [], []
    for key, fragment, title, explanation in fragments:
        proof = f"{demo_url}#claim-{key}"
        links.append(f'<a href="{proof}" data-fragment="{key}">{escape(fragment)}</a>')
        notes.append(
            f'<div class="scope-note" data-note="{key}"><h3>{title}</h3><p>{explanation}</p>'
            f'<a href="{proof}">{t("Read the source field", "Lire le champ source")}</a></div>'
        )
    sentence = t(
        f"The inventory contains {links[0]} written {links[1]}. The language of the notebooks {links[2]}.",
        f"L’inventaire compte {links[0]} rédigées {links[1]}. La langue des carnets {links[2]}.",
    )
    return (
        '<section class="specimen" aria-labelledby="specimen-heading">'
        f'<div class="spec-head"><p class="meta">{t("Fictional archive", "Archives fictives")}</p>'
        f'<h2 id="specimen-heading">{t("What does this passage establish?", "Que dit vraiment cet extrait ?")}</h2></div>'
        f'<p class="excerpt">{sentence}</p>'
        f'<p class="fragment-hint" hidden>{t("Select an underlined passage to read its annotation.", "Sélectionnez un passage souligné pour lire son annotation.")}</p>'
        f'<div class="scope-notes" id="scope-notes" aria-live="polite" aria-atomic="true">{"".join(notes)}</div>'
        f'<a class="workshop-link" href="{demo_url}#{t("workshop", "atelier")}">{t("Try the reading exercise", "Faire l’exercice de lecture")} <span aria-hidden="true">→</span></a></section>'
    )


def workshop_outline(lang):
    if lang == "fr":
        return [("inventory", "Extrait de l’inventaire"), ("atelier", "Trois affirmations à vérifier"),
                ("assertions", "Champs de l’inventaire"), ("correspondence", "Contrôle local"),
                ("observed", "Réponses de tiers")]
    return [("inventory", "Inventory excerpt"), ("workshop", "Three claims to check"),
            ("assertions", "Inventory fields"), ("correspondence", "Local check"),
            ("observed", "Third-party responses")]


def demonstration(lang, case):
    def t(en, fr):
        return localized(lang, en, fr)

    fields = assertions_by_id(case)
    count = fields["inventory.records"]["value"]
    edition = fields["inventory.edition"]["value"]
    states = {
        "supported": t("Supported", "Étayé"), "contradicted": t("Contradicted", "Contredit"),
        "unknown": t("Unknown", "Inconnu"), "not-applicable": t("Not applicable", "Sans objet"),
    }
    labels = {"fr": t("French", "Français"), "field-notebooks": t("Field notebooks", "Carnets de terrain"),
              "record": t("Record", "Notice")}

    def display(row):
        value = row["value"]
        if value is None:
            return states[row["status"]]
        if isinstance(value, bool):
            return t("Yes", "Oui") if value else t("No", "Non")
        return labels.get(value, str(value))

    sheet = (
        f'<section class="inventory" id="inventory"><h2>{t("Inventory excerpt", "Extrait de l’inventaire")}</h2>'
        f'<p class="meta">{escape(case["editor"][lang])} · {t("Edition", "Édition")} {edition}</p>'
        f'<blockquote>{t(f"This inventory contains {count} records. All are written in French. This edition contains descriptions only. It includes no reproductions of the notebooks.", f"Cet inventaire compte {count} notices, toutes rédigées en français. Cette édition contient uniquement des descriptions. Elle ne reproduit aucun carnet.")}</blockquote>'
        f'<p>{t("The inventory gives neither the number of original notebooks nor their language.", "L’inventaire ne précise ni le nombre de carnets originaux ni leur langue.")}</p></section>'
    )
    readings = [
        ("inventory.language", t(f"The {count} records are in French.", f"Les {count} notices sont en français."),
         t("The excerpt gives both the number of records and the language used to write them.", "L’extrait donne le nombre de notices et précise dans quelle langue elles sont rédigées.")),
        ("inventory.facsimiles", t("This edition reproduces the notebooks.", "Cette édition reproduit les carnets."),
         t("The edition contains descriptions only and explicitly excludes reproductions.", "L’édition contient uniquement des descriptions et exclut explicitement les reproductions.")),
        ("collection.language", t("The original notebooks are in French.", "Les carnets originaux sont en français."),
         t("The language of a description does not establish the language of the material it describes.", "La langue d’une notice ne suffit pas pour établir celle du document décrit.")),
    ]
    answers = []
    verdicts = {
        "supported": t("Supported by the excerpt", "Affirmation étayée"),
        "contradicted": t("Contradicted by the excerpt", "Affirmation contredite"),
        "unknown": t("Undocumented", "Information manquante"),
    }
    for key, statement, reason in readings:
        row = fields[key]
        sources = [key, "inventory.records"] if key == "inventory.language" else [key]
        links = " · ".join(f'<a href="#claim-{field}">{escape(fields[field][lang])}</a>' for field in sources)
        answers.append(
            f'<details data-reading="{key}"><summary>{escape(statement)}</summary>'
            f'<p><strong>{verdicts[row["status"]]}</strong> · {reason}</p>'
            f'{links}</details>'
        )
    workshop = (
        f'<section class="workshop" id="{t("workshop", "atelier")}"><h2>{t("Three claims to check", "Trois affirmations à vérifier")}</h2>'
        f'<p>{t("Read each claim against the excerpt, then open it to compare your reading with the source.", "Comparez chaque affirmation à l’extrait, puis ouvrez-la pour vérifier votre lecture.")}</p>'
        + "".join(answers) + "</section>"
    )
    scopes = [
        ("technical", t("Technical view", "Vue technique"), "inventory.edition",
         t("Read the initial HTML and open the JSON record. Both identify the edition. Indexing requires separate evidence from the search engine.", "Lisez le HTML initial et ouvrez le registre JSON. Tous deux indiquent l’édition. Pour vérifier l’indexation, il faudrait une preuve issue du moteur concerné.")),
        ("documentary", t("Documentary view", "Vue documentaire"), "inventory.unit",
         t("The inventory and the notebooks have separate identities. Check which one each statement describes. A summary can still omit that distinction.", "L’inventaire et les carnets ont des identités distinctes. Vérifiez sur lequel porte chaque affirmation. Un résumé peut encore omettre cette distinction.")),
        ("dual-web", t("Dual Web view", "Vue Dual Web"), "inventory.records",
         t("Compare the number printed in the excerpt with the count in the structured example. Whether an external system reads either value remains unknown.", "Comparez le nombre de notices donné dans l’extrait avec celui qui figure dans l’exemple structuré. La lecture de ces valeurs par un système extérieur demeure inconnue.")),
        ("governance", t("Governance view", "Vue gouvernance"), "collection.language",
         t("The stated reading rule keeps an undocumented property of the originals unknown until a relevant source establishes it. A third-party response requires its own observation.", "La règle de lecture demande de conserver une propriété des originaux comme inconnue jusqu’à ce qu’une source pertinente l’établisse. Pour savoir comment un tiers y répond, il faudrait observer sa réponse.")),
    ]
    views = "".join(
        f'<details class="view" id="view-{key}"><summary>{title}</summary><p>{body}</p>'
        f'<a href="#claim-{field}">{escape(fields[field][lang])}</a></details>'
        for key, title, field, body in scopes
    )
    rows = []
    for row in fields.values():
        key = row["id"]
        encoded = escape(json.dumps(row["value"], ensure_ascii=False, separators=(",", ":")), quote=True)
        rows.append(
            f'<tr id="claim-{key}"><th scope="row">{escape(row[lang])}</th>'
            f'<td data-assertion="{key}" data-value="{encoded}">{escape(display(row))}</td>'
            f'<td>{states[row["status"]]}</td></tr>'
        )
    sample = {
        "@context": "https://schema.org",
        "@type": "Dataset", "@id": case["id"], "name": case["title"][lang],
        "about": {"@type": "Collection", "@id": case["collection"]},
        "version": edition, "inLanguage": fields["inventory.language"]["value"],
        "mainEntity": {"@type": "ItemList", "numberOfItems": count},
    }
    table = (
        f'<section id="assertions"><h2>{t("Inventory fields", "Champs de l’inventaire")}</h2>'
        f'<table><thead><tr><th>{t("Field or claim", "Champ ou affirmation")}</th>'
        f'<th>{t("Value", "Valeur")}</th><th>{t("Evidence status", "Statut de preuve")}</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></section>'
        f'<details><summary>{t("Read the fictional inventory as JSON-LD", "Lire l’inventaire fictif en JSON-LD")}</summary>'
        f'<pre><code id="inventory-example">{escape(json.dumps(sample, ensure_ascii=False, indent=2))}</code></pre></details>'
    )
    check = (
        f'<section id="correspondence"><h2>{t("Local correspondence check", "Contrôle local de correspondance")}</h2>'
        f'<p>{t("Compare the visible table with the JSON record. The check also compares the identifiers, edition, language and record count in the displayed structured example.", "Comparez le tableau au registre JSON. Le contrôle vérifie aussi les identifiants, l’édition, la langue et le nombre de notices dans l’exemple structuré affiché.")}</p>'
        f'<button type="button" hidden id="check-case">{t("Run the local check", "Exécuter le contrôle local")}</button>'
        f'<p role="status" id="check-result">{t("Not yet executed.", "Contrôle non exécuté.")}</p>'
        f'<a href="/catalog-example.json">{t("Fictional case record (JSON)", "Registre du cas fictif (JSON)")}</a> · '
        f'<a href="/assets/site.js">{t("Check implementation", "Code du contrôle")}</a></section>'
        f'<section id="observed"><h2>{t("Third-party responses", "Réponses de tiers")}</h2>'
        f'<p>{t("The three readings above were written for this exercise. No third-party response has been collected for this inventory.", "Les trois lectures proposées ont été rédigées pour cet exercice. Aucune réponse de tiers n’a été recueillie pour cet inventaire.")}</p></section>'
    )
    return sheet + workshop + views + table + check
