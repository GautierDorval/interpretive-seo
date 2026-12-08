"""Render the bilingual documentation from explicit page pairs using the standard library."""

from __future__ import annotations

import json
import re
import unicodedata
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://interpretive-seo.org"
LOCALES = {"en": "en", "fr": "fr-CA"}
TERM_ID = SITE + "/interpretive-seo.jsonld#interpretive-seo"
TERM_ALIAS = SITE + "/#term"
GROUPS = (
    "overview",
    "foundations",
    "entities",
    "dual-web",
    "governance",
    "applications",
    "references",
)


def read_page(file):
    doc = json.loads(file.read_text(encoding="utf-8"))
    for lang in LOCALES:
        for section in doc[lang]["sections"]:
            if group := section.get("resourceGroup"):
                section["resources"] = [
                    {"path": path, "label": labels[lang]}
                    for path, labels in doc["resourceGroups"][group].items()
                ]
    return doc


PAGES = {
    doc["id"]: doc
    for file in sorted((ROOT / "content/pages").glob("*.json"))
    if (doc := read_page(file))
}
SOURCES = json.loads((ROOT / "content/sources.json").read_text(encoding="utf-8"))
IDENTITY = json.loads((ROOT / "content/governance/links.json").read_text(encoding="utf-8"))
AUTHOR = IDENTITY["author"]
PAGUP = IDENTITY["professional_context"]
KINDS = {
    "guide": ("Documentation", "Documentation"),
    "history": ("Edition history", "Historique"),
    "context": ("Provenance", "Provenance"),
    "definition": ("Term definition", "Définition de référence"),
    "evidence": ("Published observations", "Observations publiées"),
    "references": ("Bibliography", "Bibliographie"),
    "search": ("Documentation", "Documentation"),
}
GROUP_LABELS = {
    "en": [
        "Overview",
        "SEO foundations",
        "Content and entities",
        "Dual Web",
        "Interpretive Governance",
        "Applications",
        "References",
    ],
    "fr": [
        "Comprendre",
        "Fondations du SEO",
        "Contenus et entités",
        "Dual Web",
        "Gouvernance interprétative",
        "Applications",
        "Références",
    ],
}


def tr(lang, en, fr):
    return fr if lang == "fr" else en


def route(key, lang):
    return PAGES[key][lang]["route"]


def alternates(key):
    return {code: SITE + route(key, lang) for code, lang in
            (("en", "en"), ("fr", "fr"), ("fr-CA", "fr"), ("x-default", "en"))}


def breadcrumbs(key, lang):
    group = PAGES[key]["group"]
    items = [("home", tr(lang, "Home", "Accueil"))]
    if group and group != key:
        items.append((group, GROUP_LABELS[lang][GROUPS.index(group)]))
    return items + [(key, PAGES[key][lang]["title"])]


def page_link(key, lang, label=None, css="", current=False):
    attrs = f' class="{css}"' if css else ""
    if current:
        attrs += ' aria-current="page"'
    return f'<a href="{route(key, lang)}"{attrs}>{escape(label or PAGES[key][lang]["title"])}</a>'


def profile_link(profile, lang):
    return f'<a href="{escape(profile["about"][lang])}">{escape(profile["name"])}</a>'


def attribution(lang):
    author, organization = profile_link(AUTHOR, lang), profile_link(PAGUP, lang)
    return tr(lang, f"By {author}, founder of {organization}", f"Par {author}, fondateur de {organization}")


def source_title(source, lang):
    return source.get("titles", {}).get(lang, source["title"])


def anchor(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def json_html(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )


def section_text(section):
    yield section["heading"]
    yield from section["paragraphs"]
    for resource in section.get("resources", []):
        yield resource["label"]
        yield resource["path"]
    table = section.get("table")
    if table:
        yield table["caption"]
        yield from table["headers"]
        for row in table["rows"]:
            yield from row
    for code in section.get("examples", []):
        yield code["label"]
        yield code["text"]


def text_for_search(key, lang):
    page = PAGES[key][lang]
    return " ".join(
        [
            page["title"],
            page["summary"],
            *[text for section in page["sections"] for text in section_text(section)],
        ]
    )


def search_page(lang):
    entries = []
    other = tr(lang, "fr", "en")
    keys = ["definition", *(key for key in PAGES if key not in ("definition", "search", "home"))]
    for key in keys:
        doc = PAGES[key]
        loc = doc[lang]
        group = doc["group"]
        label = GROUP_LABELS[lang][GROUPS.index(group)] if group else tr(lang, *KINDS[doc["kind"]])
        haystack = text_for_search(key, lang) + " " + doc[other]["title"]
        entries.append(
            f'<li data-search="{escape(haystack, quote=True)}"><small>{escape(label)} · {LOCALES[lang]}</small>'
            f"<h2>{page_link(key, lang)}</h2><p>{escape(loc['summary'])}</p></li>"
        )
    field = tr(
        lang,
        "Search by term, question or acronym",
        "Rechercher un terme, une question ou un sigle",
    )
    empty = tr(
        lang,
        "Try a shorter term such as “entity”, “GEO” or “source”.",
        "Essayez un terme plus court comme « entité », « GEO » ou « source ».",
    )
    return (
        f'<div data-search-ui hidden><label for="query">{field}</label><input type="search" id="query" autocomplete="off">'
        f'<p role="status" id="result-count"></p><p id="empty-results" hidden>{empty}</p></div>'
        f'<ul class="results" id="results">{"".join(entries)}</ul>'
    )


def paragraphs(section, lang):
    body = "".join(f"<p>{escape(p)}</p>" for p in section["paragraphs"])
    table = section.get("table")
    if table:
        headers = "".join(f'<th scope="col">{escape(cell)}</th>' for cell in table["headers"])
        rows = []
        for first, *rest in table["rows"]:
            rows.append('<tr><th scope="row">' + escape(first) + '</th>' +
                        "".join(f"<td>{escape(cell)}</td>" for cell in rest) + "</tr>")
        caption = escape(table["caption"])
        hint = tr(lang, "Scroll across to read every column.", "Faites défiler le tableau pour lire toutes les colonnes.")
        body += (f'<p class="table-hint">{hint}</p><div class="table-scroll" tabindex="0" role="region" aria-label="{caption}"><table>'
                 f'<caption>{caption}</caption><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    for example in section.get("examples", []):
        label = escape(example["label"])
        body += (f'<figure class="code-example"><figcaption>{label}</figcaption>'
                 f'<pre tabindex="0" aria-label="{label}"><code>{escape(example["text"])}</code></pre></figure>')
    refs = [profile_link(profile, lang) for profile in (AUTHOR, PAGUP)] if section.get("biography") else []
    for key in section.get("sources", []):
        ref = SOURCES[key]
        refs.append(f'<a href="{escape(ref["url"])}">{escape(source_title(ref, lang))}</a>')
    if refs:
        body += (
            f'<p class="citations"><strong>{tr(lang, "Sources", "Sources")}</strong> '
            + " · ".join(refs)
            + "</p>"
        )
    if "topic" in section:
        body += f'<p class="topic-link">{page_link(section["topic"], lang)}</p>'
    if resources := section.get("resources"):
        items = "".join(
            f'<li><a href="{escape(item["path"])}"><span>{escape(item["label"])}</span>'
            f'<code>{escape(item["path"])}</code></a></li>'
            for item in resources
        )
        body += f'<ul class="resource-files">{items}</ul>'
    return body


def bibliography(lang):
    labels = {
        "publication": ("Editions by Gautier Dorval", "Éditions de Gautier Dorval"),
        "literature": ("Comparative literature", "Littérature comparative"),
        "platform": ("Platforms and standards", "Plateformes et normes"),
        "reference": ("Specialized references", "Références spécialisées"),
        "history": ("Versioned sources", "Sources versionnées"),
    }
    parts = [
        '<p><a href="/references.bib">'
        + tr(
            lang,
            "Download the bibliography (BibTeX)",
            "Télécharger la bibliographie (BibTeX)",
        )
        + "</a></p>"
    ]
    for kind, names in labels.items():
        parts.append(
            f'<section><h2 id="{kind}">{tr(lang, *names)}</h2><ul class="references">'
        )
        for key, src in SOURCES.items():
            if src["kind"] != kind or key == "eac-" + tr(lang, "fr", "en"):
                continue
            parts.append(
                f'<li><a href="{escape(src["url"])}">{escape(source_title(src, lang))}</a><small>'
                f"{escape(src['author'])} · {escape(src['edition'])}</small><p>{escape(src[lang])}</p></li>"
            )
        parts.append("</ul></section>")
    return "".join(parts)


def group_nav(lang, key):
    links = []
    for group, label in zip(GROUPS, GROUP_LABELS[lang]):
        css = "parent-topic" if group == PAGES[key]["group"] and group != key else ""
        links.append(page_link(group, lang, label, css, current=group == key))
    contents = tr(lang, "Contents", "Sommaire")
    nav = (
        f'<nav aria-label="{contents}">'
        + page_link("home", lang, tr(lang, "Home", "Accueil"), current=key == "home")
        + page_link("definition", lang, tr(lang, "Definition", "Définition"), current=key == "definition")
        + '<div class="rail-topics">' + "".join(links) + "</div>"
        + page_link("observations", lang, tr(lang, "Published observations", "Observations publiées"), current=key == "observations")
        + "</nav>"
    )
    return (
        f'<aside class="rail" aria-label="{contents}"><div class="desktop-nav"><p class="rail-title">{contents}</p>{nav}</div>'
        f'<details class="mobile-nav"><summary>{contents}</summary>{nav}</details></aside>'
    )


def home(lang, version):
    definition = PAGES["definition"][lang]
    title = escape(PAGES["home"][lang]["title"])
    first, _, last = title.rpartition(" ")
    display = f"{first} <em>{last}</em>" if lang == "fr" else f"<em>{first}</em> {last}"
    canonical = route("definition", lang)
    hero = (
        f'<section class="hero" aria-labelledby="term"><div class="term-heading"><h1 id="term">{display}</h1>'
        f'<p class="byline">{attribution(lang)}</p></div><div class="term-entry">'
        f'<p class="edition">{tr(lang, "Reference definition", "Définition de référence")} · {version}</p>'
        f'<blockquote cite="{canonical}">{escape(definition["summary"])}</blockquote>'
        f'{page_link("definition", lang, tr(lang, "Read the annotated definition", "Lire la définition commentée"), "definition-link")}</div></section>'
    )
    parts = []
    for section in definition["sections"]:
        if "topic" in section:
            label = escape(section["heading"])
            fragment = anchor(section["heading"])
            parts.append(
                f'<li><h3><a href="{canonical}#{fragment}">{label}</a></h3>'
                f'<p>{escape(section["paragraphs"][0])}</p></li>'
            )
    resources = (page_link("references", lang), page_link("versions", lang), page_link("context", lang))
    return (
        hero
        + f'<section class="directory" aria-labelledby="components"><h2 id="components">{tr(lang, "Understanding the definition", "Comprendre la définition")}</h2>'
        + '<ul>' + "".join(parts) + '</ul></section>'
        + f'<section class="reading"><h2>{tr(lang, "Sources and authorship", "Sources et attribution")}</h2><ul>'
        + "".join(f"<li>{link}</li>" for link in resources) + "</ul></section>"
        + "".join(
            f'<section class="reading"><h2 id="{anchor(item["heading"])}">{escape(item["heading"])}</h2>'
            f'{paragraphs(item, lang)}</section>'
            for item in PAGES["home"][lang]["sections"]
        )
    )


def nav_head(key, lang):
    other = tr(lang, "fr", "en")
    switch = tr(lang, "Français", "English")
    return (
        f'<header class="mast"><div class="bar"><a class="brand" href="{route("home", lang)}">'
        f'<img src="/assets/logo.svg" alt="" width="32" height="32">{tr(lang, "Interpretive SEO", "SEO interprétatif")}</a>'
        f'<nav aria-label="{tr(lang, "Main navigation", "Navigation principale")}" id="primary-nav">'
        f"{page_link('definition', lang, tr(lang, 'Definition', 'Définition'), current=key == 'definition')}"
        f'<a class="search-link" href="{route("search", lang)}"'
        + (' aria-current="page"' if key == "search" else '')
        + f'>{tr(lang, "Search", "Recherche")}</a>'
        + f'<a lang="{other}" hreflang="{LOCALES[other]}" href="{route(key, other)}" title="{switch}">'
        f'<span class="lang-name">{switch}</span><span class="lang-short">{other.upper()}</span></a></nav></div></header>'
    )


def document(key, lang, version):
    doc = PAGES[key]
    loc = doc[lang]
    section_links = "".join(
        f'<a href="#{anchor(s["heading"])}">{escape(s["heading"])}</a>'
        for s in loc["sections"]
    )
    body = "".join(
        f'<section><h2 id="{anchor(s["heading"])}">{escape(s["heading"])}</h2>{paragraphs(s, lang)}</section>'
        for s in loc["sections"]
    )
    if key == "references":
        body += bibliography(lang)
    if key == "search":
        body += search_page(lang)
    kind = tr(lang, *KINDS[doc["kind"]])
    home_title = tr(lang, "Home", "Accueil")
    toc_title = tr(lang, "On this page", "Dans cette page")
    toc = (
        f'<details class="toc"><summary>{toc_title}</summary><nav aria-label="{toc_title}">{section_links}</nav></details>'
        if section_links
        else ""
    )
    related = "".join(f"<li>{page_link(r, lang)}</li>" for r in doc["related"])
    trail = ' <span aria-hidden="true">/</span> '.join(
        page_link(item, lang, label) if item != key else f'<span aria-current="page">{escape(label)}</span>'
        for item, label in breadcrumbs(key, lang)
    )
    return (
        f'<div class="layout"><div class="toc-col">{toc}</div><article>'
        f'<nav class="crumb" aria-label="{tr(lang, "Breadcrumb", "Fil d’Ariane")}">{trail}</nav>'
        f'<p class="byline">{kind} · {version}</p><h1>{escape(loc["title"])}</h1><p class="lead">{escape(loc["summary"])}</p>'
        f'{body}<footer class="next"><h2>{tr(lang, "Continue reading", "Poursuivre la lecture")}</h2><ul>{related}</ul></footer></article></div>'
    )


def render(key, lang, version, edition):
    loc = PAGES[key][lang]
    url = SITE + loc["route"]
    title = loc["seoTitle"]
    description = escape(loc["metaDescription"])
    language_links = "".join(f'<link rel="alternate" hreflang="{code}" href="{href}">'
                             for code, href in alternates(key).items())
    indexing = '<meta name="robots" content="noindex, follow">' if key == "search" else ""
    alt = tr(lang, "Interpretive SEO, definition by Gautier Dorval", "SEO interprétatif, définition de Gautier Dorval")
    social_image = f"{SITE}/assets/og-{lang}-060.png"
    graph = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": url + "#webpage",
        "url": url,
        "name": loc["title"],
        "description": loc["summary"],
        "inLanguage": LOCALES[lang],
        "version": version,
        "dateModified": loc["modified"],
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "Interpretive SEO"},
        "about": {"@id": TERM_ID},
        "author": {
            "@type": "Person",
            "@id": AUTHOR["id"],
            "name": AUTHOR["name"],
            "url": AUTHOR["about"][lang],
        },
    }
    if key != "home":
        graph["breadcrumb"] = {"@type": "BreadcrumbList", "@id": url + "#breadcrumb",
                               "itemListElement": [
                                   {"@type": "ListItem", "position": i, "name": label, "item": SITE + route(item, lang)}
                                   for i, (item, label) in enumerate(breadcrumbs(key, lang), start=1)]}
    if key in ("home", "context"):
        graph["mentions"] = {"@type": "Organization", "@id": PAGUP["id"], "name": PAGUP["name"],
                             "url": PAGUP["about"][lang], "founder": {"@id": AUTHOR["id"]}}
    if key == "definition":
        graph["mainEntity"] = graph["about"]
    main = home(lang, version) if key == "home" else document(key, lang, version)
    return f"""<!doctype html>
<html lang="{LOCALES[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{description}"><link rel="canonical" href="{url}">{indexing}
{language_links}
<meta property="og:type" content="website"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{description}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{social_image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{alt}"><meta property="og:locale" content="{tr(lang, "en_US", "fr_CA")}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{escape(title)}"><meta name="twitter:description" content="{description}"><meta name="twitter:image" content="{social_image}"><meta name="twitter:image:alt" content="{alt}">
<link rel="icon" href="/favicon.svg"><link rel="stylesheet" href="/assets/style.css"><script defer src="/assets/site.js"></script>
<script type="application/ld+json">{json_html(graph)}</script></head>
<body><a class="skip" href="#main">{tr(lang, "Skip to content", "Aller au contenu")}</a>{nav_head(key, lang)}
<div class="shell">{group_nav(lang, key)}<main id="main" tabindex="-1">{main}</main></div><footer class="site-footer"><div>Gautier Dorval · {tr(lang, "Documentation edition", "Édition documentaire")} {edition}</div>
<nav aria-label="{tr(lang, "Related references", "Références associées")}">{page_link("ai-policy", lang, current=key == "ai-policy")}{page_link("context", lang)}{page_link("versions", lang)}<a href="https://interpretive-governance.org/">Interpretive Governance</a>
<a href="https://inferenslab.org/">InferensLab</a><a href="/doctrine-index.json">{tr(lang, "Machine index", "Index machine")}</a></nav></footer></body></html>
"""
