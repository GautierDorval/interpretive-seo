"""Render the bilingual documentation from explicit page pairs using the standard library."""

from __future__ import annotations

import json
import re
import unicodedata
from html import escape
from pathlib import Path

from site_example import annotated_excerpt, demonstration, workshop_outline

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://interpretive-seo.org"
LOCALES = {"en": "en", "fr": "fr-CA"}
GROUPS = (
    "overview",
    "foundations",
    "entities",
    "dual-web",
    "governance",
    "applications",
    "references",
)
PAGES = {
    doc["id"]: doc
    for file in sorted((ROOT / "content/pages").glob("*.json"))
    if (doc := json.loads(file.read_text(encoding="utf-8")))
}
SOURCES = json.loads((ROOT / "content/sources.json").read_text(encoding="utf-8"))
IDENTITY = json.loads((ROOT / "content/governance/links.json").read_text(encoding="utf-8"))
AUTHOR = IDENTITY["author"]
PAGUP = IDENTITY["professional_context"]
EXAMPLE = json.loads(
    (ROOT / "content/catalog-example.json").read_text(encoding="utf-8")
)
KINDS = {
    "guide": ("Documentation", "Documentation"),
    "history": ("Edition history", "Historique"),
    "context": ("Provenance", "Provenance"),
    "definition": ("Term definition", "Définition de référence"),
    "evidence": ("Published observations", "Observations publiées"),
    "references": ("Bibliography", "Bibliographie"),
    "demo": ("Teaching case", "Cas pédagogique"),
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


def anchor(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def json_html(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )


def text_for_search(key, lang):
    page = PAGES[key][lang]
    return " ".join(
        [
            page["title"],
            page["summary"],
            *[s["heading"] for s in page["sections"]],
            *[p for s in page["sections"] for p in s["paragraphs"]],
        ]
    )


def search_page(lang):
    entries = []
    other = tr(lang, "fr", "en")
    for key, doc in PAGES.items():
        if key in ("search", "home"):
            continue
        loc = doc[lang]
        group = doc["group"]
        label = GROUP_LABELS[lang][GROUPS.index(group)] if group else ""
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
    refs = [profile_link(profile, lang) for profile in (AUTHOR, PAGUP)] if section.get("biography") else []
    for key in section.get("sources", []):
        ref = SOURCES[key]
        refs.append(f'<a href="{escape(ref["url"])}">{escape(ref["title"])}</a>')
    if refs:
        body += (
            f'<p class="citations"><strong>{tr(lang, "Sources", "Sources")}</strong> '
            + " · ".join(refs)
            + "</p>"
        )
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
                f'<li><a href="{escape(src["url"])}">{escape(src["title"])}</a><small>'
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
        + '<div class="rail-topics">' + "".join(links) + "</div>"
        + page_link("demo", lang, tr(lang, "Reading workshop", "Atelier de lecture"), current=key == "demo")
        + page_link("observations", lang, tr(lang, "Published observations", "Observations publiées"), current=key == "observations")
        + "</nav>"
    )
    return (
        f'<aside class="rail"><div class="desktop-nav"><p class="rail-title">{contents}</p>{nav}</div>'
        f'<details class="mobile-nav"><summary>{contents}</summary>{nav}</details></aside>'
    )


def home(lang):
    title = escape(PAGES["home"][lang]["title"])
    first, _, last = title.rpartition(" ")
    display = f'{first} <em>{last}</em>' if lang == "fr" else f'<em>{first}</em> {last}'
    doors = (
        page_link(
            "definition",
            lang,
            tr(lang, "Read the definition", "Lire la définition"),
            "button",
        )
        + '<a class="text-action" href="#documentation">'
        + tr(lang, "Explore the documentation", "Explorer la documentation")
        + "</a>"
        + page_link(
            "applications",
            lang,
            tr(lang, "Explore examples", "Parcourir les exemples"),
            "text-action",
        )
    )
    hero = (
        f'<section class="hero"><div class="cover"><p class="byline">{attribution(lang)}</p><h1>{display}</h1>'
        f'<p class="lead">{escape(PAGES["home"][lang]["summary"])}</p><div class="actions">{doors}</div></div>'
        + annotated_excerpt(lang, EXAMPLE, route("demo", lang)) + "</section>"
    )
    directory = []
    for i, key in enumerate(GROUPS):
        directory.append(
            f"<li><h3>{page_link(key, lang, GROUP_LABELS[lang][i])}</h3><p>{escape(PAGES[key][lang]['summary'])}</p></li>"
        )
    return (
        hero
        + '<section id="documentation" class="directory"><h2>Documentation</h2><ul>'
        + "".join(directory)
        + '</ul></section><section class="reading"><h2>'
        + tr(lang, "Sources and published evidence", "Sources et observations publiées")
        + "</h2><p>"
        + page_link("observations", lang)
        + " · "
        + page_link("references", lang)
        + " · "
        + page_link("versions", lang)
        + "</p></section>"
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
        + f'<a lang="{other}" hreflang="{LOCALES[other]}" href="{route(key, other)}" aria-label="{switch}">'
        f'<span class="lang-name">{switch}</span><span class="lang-short" aria-hidden="true">{other.upper()}</span></a></nav></div></header>'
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
    if key == "demo":
        body += demonstration(lang, EXAMPLE)
        section_links += "".join(
            f'<a href="#{fragment}">{label}</a>' for fragment, label in workshop_outline(lang)
        )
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
    trail = page_link("home", lang, home_title)
    if doc["group"] and doc["group"] != key:
        trail += ' <span aria-hidden="true">/</span> ' + page_link(
            doc["group"], lang, GROUP_LABELS[lang][GROUPS.index(doc["group"])]
        )
    return (
        f'<div class="layout"><aside class="toc-col">{toc}</aside><article>'
        f'<nav class="crumb" aria-label="{tr(lang, "Breadcrumb", "Fil d’Ariane")}">{trail}</nav>'
        f'<p class="byline">{kind} · {version}</p><h1>{escape(loc["title"])}</h1><p class="lead">{escape(loc["summary"])}</p>'
        f'{body}<footer class="next"><h2>{tr(lang, "Continue reading", "Poursuivre la lecture")}</h2><ul>{related}</ul></footer></article></div>'
    )


def render(key, lang, version, edition):
    loc = PAGES[key][lang]
    other = tr(lang, "fr", "en")
    url = SITE + loc["route"]
    title = (
        loc["title"]
        if key == "home"
        else loc["title"] + " | " + PAGES["home"][lang]["title"]
    )
    graph = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": url + "#webpage",
        "url": url,
        "name": loc["title"],
        "description": loc["summary"],
        "inLanguage": LOCALES[lang],
        "version": version,
        "isPartOf": {"@id": SITE + "/#website"},
        "about": {"@id": SITE + "/interpretive-seo.jsonld#interpretive-seo"},
        "author": {
            "@type": "Person",
            "@id": AUTHOR["id"],
            "name": AUTHOR["name"],
            "url": AUTHOR["about"][lang],
        },
    }
    if key in ("home", "context"):
        graph["mentions"] = {"@type": "Organization", "@id": PAGUP["id"], "name": PAGUP["name"],
                             "url": PAGUP["about"][lang], "founder": {"@id": AUTHOR["id"]}}
    main = home(lang) if key == "home" else document(key, lang, version)
    return f"""<!doctype html>
<html lang="{LOCALES[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(loc["summary"])}"><link rel="canonical" href="{url}">
<link rel="alternate" hreflang="{LOCALES[lang]}" href="{url}"><link rel="alternate" hreflang="{LOCALES[other]}" href="{SITE}{route(key, other)}">
<meta property="og:type" content="website"><meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(loc["summary"])}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/og.png"><meta property="og:locale" content="{tr(lang, "en_US", "fr_CA")}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg"><link rel="stylesheet" href="/assets/style.css"><script defer src="/assets/site.js"></script>
<script type="application/ld+json">{json_html(graph)}</script></head>
<body><a class="skip" href="#main">{tr(lang, "Skip to content", "Aller au contenu")}</a>{nav_head(key, lang)}
<div class="shell">{group_nav(lang, key)}<main id="main" tabindex="-1">{main}</main></div><footer class="site-footer"><div>Gautier Dorval · {tr(lang, "Documentation edition", "Édition documentaire")} {edition}</div>
<nav aria-label="{tr(lang, "Related references", "Références associées")}">{page_link("context", lang)}{page_link("versions", lang)}<a href="https://interpretive-governance.org/">Interpretive Governance</a>
<a href="https://inferenslab.org/">InferensLab</a><a href="/doctrine-index.json">{tr(lang, "Machine index", "Index machine")}</a></nav></footer></body></html>
"""
