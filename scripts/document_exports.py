"""Generate publication formats from the same page, source and route registries."""

from xml.etree import ElementTree as ET

from site_documents import AUTHOR, PAGUP, LOCALES, PAGES, ROOT, SITE, SOURCES, TERM_ALIAS, TERM_ID, alternates, route, source_title


def write(relative, content):
    target = ROOT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def markdown_page(key, lang):
    loc = PAGES[key][lang]
    blocks = [f"# {loc['title']}", loc["summary"]]
    for section in loc["sections"]:
        blocks.extend(["## " + section["heading"], *section["paragraphs"]])
        table = section.get("table")
        if table:
            def row(cells):
                return "| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |"
            rows = [row(table["headers"]), row(["---"] * len(table["headers"]))]
            rows.extend(row(cells) for cells in table["rows"])
            blocks.extend([table["caption"], "\n".join(rows)])
        for example in section.get("examples", []):
            blocks.extend([example["label"], "```" + example["language"] + "\n" + example["text"] + "\n```"])
        if section.get("biography"):
            blocks.extend(f'[{profile["name"]}]({profile["about"][lang]})' for profile in (AUTHOR, PAGUP))
        if "topic" in section:
            topic = PAGES[section["topic"]][lang]
            blocks.append(f'[{topic["title"]}]({SITE}{topic["route"]})')
        if resources := section.get("resources"):
            blocks.append("\n".join(
                f"- {item['label']} · [`{item['path']}`]({SITE}{item['path']})" for item in resources
            ))
        for source in section.get("sources", []):
            item = SOURCES[source]
            blocks.append(f"[{source_title(item, lang)}]({item['url']})")
    if key == "references":
        for source in SOURCES.values():
            blocks.append(f"- [{source_title(source, lang)}]({source['url']}) · {source['author']} · {source['edition']} · {source[lang]}")
    if key == "search":
        blocks.extend(f"- [{doc[lang]['title']}]({SITE}{doc[lang]['route']})" for doc in PAGES.values())
    return "\n\n".join(blocks)


def sitemap():
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    alt = "http://www.w3.org/1999/xhtml"
    ET.register_namespace("", ns)
    ET.register_namespace("xhtml", alt)
    root = ET.Element(f"{{{ns}}}urlset")
    for key, doc in PAGES.items():
        if key == "search":
            continue
        for lang in LOCALES:
            elem = ET.SubElement(root, f"{{{ns}}}url")
            ET.SubElement(elem, f"{{{ns}}}loc").text = SITE + doc[lang]["route"]
            ET.SubElement(elem, f"{{{ns}}}lastmod").text = doc[lang]["modified"]
            for locale, href in alternates(key).items():
                ET.SubElement(
                    elem,
                    f"{{{alt}}}link",
                    rel="alternate",
                    hreflang=locale,
                    href=href,
                )
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        root, encoding="unicode"
    )


def bibliography():
    records = []
    for key, src in SOURCES.items():
        fields = {
            "title": src["title"],
            "author": ("{" + src["author"] + "}") if src.get("organizationAuthor") else src.get("bibAuthors", src["author"].replace(" et al.", " and others")),
            "url": src["url"],
            "note": src["edition"],
        }
        if src.get("year"):
            fields["year"] = str(src["year"])
        if src.get("doi"):
            fields["doi"] = src["doi"]
        body = ",\n".join(
            "  " + field + " = {" + value.replace("&", r"\&") + "}"
            for field, value in fields.items()
        )
        records.append("@misc{" + key + ",\n" + body + "\n}")
    return "\n\n".join(records)


def export_documents(version, edition, machine, concept_release_date):
    routes = [d[lang]["route"] for d in PAGES.values() for lang in LOCALES]
    heading = f"Interpretive SEO · v{version} ({concept_release_date}) · Documentation {edition['edition']}"
    write(
        "definition.md",
        heading
        + "\n\n"
        + "\n\n".join(markdown_page("definition", lang) for lang in LOCALES),
    )
    guide = (
        f"# {heading}\n\n{PAGES['definition']['en']['summary']}\n\n{PAGES['definition']['fr']['summary']}\n\n"
        "The paired definition pages govern the term. This non-commercial reference explains the concept through its SEO foundations, Dual Web, Interpretive Governance and versioned sources. "
        "Use the relevant edition for a source claim, platform documentation for platform behaviour and observations for empirical results. "
        "Claims of external adoption require evidence from the system concerned.\n\n"
        f"- Definition: {SITE}/definition/\n- Définition: {SITE}/fr/definition/\n- Inventory: {SITE}/doctrine-index.json\n"
        f"- Version concordance: {SITE}/versions/\n- Source policy: {SITE}/ai-governance.json\n"
        f"- AI policy: {SITE}{route('ai-policy', 'en')}\n- Politique IA: {SITE}{route('ai-policy', 'fr')}\n"
        f"- Author of the concept: {AUTHOR['name']} · {AUTHOR['about']['en']} · {AUTHOR['about']['fr']}\n"
        f"- Biographical context: {AUTHOR['name']} founded {PAGUP['name']} · {PAGUP['about']['en']} · {PAGUP['about']['fr']}\n"
        "- Parent framework: https://interpretive-governance.org/\n- InferensLab research website: https://inferenslab.org/"
    )
    write("llms.txt", guide)
    write(
        "llms-full.txt",
        guide
        + "\n\n"
        + "\n\n".join(
            markdown_page(key, lang)
            for key in ["definition", *(key for key in PAGES if key != "definition")]
            for lang in LOCALES
        ),
    )
    write("sitemap.xml", sitemap())
    write("references.bib", bibliography())
    lines = [
        f"# Dual Web index · v{version}",
        "",
        "## Published pages",
        *["- " + SITE + r for r in routes],
        "",
        "## Public machine resources",
        *["- " + SITE + "/" + f for f in machine],
    ]
    write("dualweb-index.md", "\n".join(lines))
    write("readme.llm.txt", guide)
    write(
        "llm-guidelines.md",
        guide
        + "\n\nWhen the object, edition or source is ambiguous, state what evidence is missing. "
        "The InferensLab research website documents observations within each study’s scope. A factual conflict calls for an examination of source competence.",
    )
    redirects = [
        "/definition.html /definition/ 301",
        "/fr/definition.html /fr/definition/ 301",
        "/demonstrator /definition/ 301",
        "/demonstrator/ /definition/ 301",
        "/fr/demonstrateur /fr/definition/ 301",
        "/fr/demonstrateur/ /fr/definition/ 301",
    ]
    write(
        "_redirects",
        "\n".join(redirects + [f"{r[:-1]} {r} 301" for r in routes if r != "/"]),
    )
    write(
        "404.html",
        f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><link rel="stylesheet" href="/assets/style.css"><title>404 | Interpretive SEO</title>
<main><h1>404</h1><p>Page unavailable. <a href="/">English documentation</a></p>
<p lang="fr-CA">Page introuvable. <a href="/fr/">Documentation française</a></p></main>
<footer class="site-footer"><nav aria-label="AI policy / Politique IA">
<a href="{route('ai-policy', 'en')}">{PAGES['ai-policy']['en']['title']}</a>
<a lang="fr-CA" href="{route('ai-policy', 'fr')}">{PAGES['ai-policy']['fr']['title']}</a></nav></footer></html>""",
    )


def project_graphs(read, write_json, version, date):
    descs = [
        {"@language": locale, "@value": PAGES["definition"][lang]["summary"]}
        for lang, locale in LOCALES.items()
    ]
    term = read("interpretive-seo.jsonld")
    if term["@id"] != TERM_ID:
        raise ValueError("Dedicated term ID differs from the page reference")
    term.update({"description": descs, "url": SITE + "/definition/", "sameAs": {"@id": TERM_ALIAS}})
    term["subjectOf"] = [
        {
            "@type": "WebPage",
            "url": SITE + route("definition", l),
            "inLanguage": v,
            "version": version,
        }
        for l, v in LOCALES.items()
    ]
    write_json("interpretive-seo.jsonld", term)
    graph = read("entity-graph.jsonld")
    for node in graph["@graph"]:
        if node["@id"] == SITE + "/#website":
            node["about"] = {"@id": TERM_ID}
            node["description"] = (
                "Non-commercial bilingual reference explaining Interpretive SEO."
            )
            node["author"] = {"@id": AUTHOR["id"]}
            node["mentions"].append({"@id": PAGUP["id"]})
    graph["@graph"].extend([
        {key: value for key, value in term.items() if key != "@context"},
        {"@type": "Person", "@id": AUTHOR["id"], "name": AUTHOR["name"], "url": AUTHOR["canonical_identity"]},
        {"@type": "Organization", "@id": PAGUP["id"], "name": PAGUP["name"], "url": PAGUP["url"],
         "founder": {"@id": AUTHOR["id"]}},
    ])
    write_json("entity-graph.jsonld", graph)
