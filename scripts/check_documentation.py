"""Validate the actual served HTML and the relations among routes, languages and projections."""
from __future__ import annotations

import json
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from site_documents import AUTHOR, PAGUP, LOCALES, PAGES, ROOT, SITE


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.alternates = {}
        self.canonical = []
        self.h1 = 0
        self.lang = None
        self.quotations = {}
        self.quote_source = None
        self.graphs = []
        self.refresh = False
        self.in_graph = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        if a.get("id"):
            if a["id"] in self.ids:
                raise ValueError(f'Duplicate fragment {a["id"]}')
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical.append(a.get("href"))
        if tag == "link" and a.get("hreflang"):
            self.alternates[a["hreflang"]] = a["href"]
        if tag == "script":
            self.in_graph = a.get("type") == "application/ld+json"
        if tag == "meta" and a.get("http-equiv","").lower() == "refresh":
            self.refresh = True
        if tag == "blockquote" and a.get("cite"):
            self.quote_source = a["cite"]
            self.quotations[self.quote_source] = ""

    def handle_data(self, data):
        if self.quote_source:
            self.quotations[self.quote_source] += data
        if self.in_graph:
            self.graphs.append(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "blockquote":
            self.quote_source = None
        if tag == "script":
            self.in_graph = False


def verify_docs():
    public = ROOT / "public"
    pages = {}
    for key, doc in PAGES.items():
        # Translations share the document structure and evidence bindings. Wording is reviewed bilingually.
        def evidence(loc):
            return [sorted("eac" if key in {"eac-fr", "eac-en"} else key for key in section.get("sources", [])) for section in loc["sections"]]
        if evidence(doc["en"]) != evidence(doc["fr"]):
            raise ValueError(f"Translation section or source mismatch in {key}")
        translations = {code:SITE+doc[l]["route"] for l,code in LOCALES.items()}
        for lang, code in LOCALES.items():
            loc = doc[lang]
            path = loc["route"]
            if path in pages or not path.startswith("/") or not path.endswith("/"):
                raise ValueError(f"Duplicate or malformed route {path}")
            date.fromisoformat(loc["modified"])
            html = (public/path.strip("/")/"index.html").read_text(encoding="utf8")
            page = Page(html)
            pages[path] = page
            if (page.lang, page.h1, page.canonical, page.alternates, page.refresh) != (code, 1, [SITE+path], translations, False):
                raise ValueError(f"Language, title, canonical, alternate or refresh mismatch on {path}")
            if len(page.graphs) != 1 or page.graphs[0]["url"] != SITE+path or page.graphs[0]["description"] != loc["summary"]:
                raise ValueError(f"Structured description differs from the page source at {path}")
            if page.graphs[0]["author"].get("@id") != AUTHOR["id"]:
                raise ValueError(f"Author identity missing at {path}")
            if key in {"home", "context"}:
                organization = page.graphs[0].get("mentions", {})
                if (organization.get("@id") != PAGUP["id"] or organization.get("founder") != {"@id": AUTHOR["id"]} or
                        not {profile["about"][lang] for profile in (AUTHOR, PAGUP)} <= set(page.links)):
                    raise ValueError(f"Localized author and founder attribution missing at {path}")
            if page.ids & {"offer", "offer-example", "request-controls", "check-case", "specimen-heading"} or 'itemOffered' in html:
                raise ValueError(f"Commercial example on an explanatory page at {path}")
            definition = PAGES["definition"][lang]
            if key == "home" and page.quotations.get(definition["route"]) != definition["summary"]:
                raise ValueError(f"Home does not quote the canonical definition at {path}")
            if key == "definition" and page.graphs[0].get("mainEntity") != {"@id": SITE + "/interpretive-seo.jsonld#interpretive-seo"}:
                raise ValueError(f"The defining page must identify its term at {path}")
    graph = json.loads((public / "entity-graph.jsonld").read_text(encoding="utf8"))
    entities = {node["@id"]: node for node in graph["@graph"]}
    if (entities[SITE + "/#website"].get("author") != {"@id": AUTHOR["id"]} or
            entities[AUTHOR["id"]]["@type"] != "Person" or entities[PAGUP["id"]].get("founder") != {"@id": AUTHOR["id"]}):
        raise ValueError("Machine graph differs from authorship and biographical attribution")
    for path, page in pages.items():
        for href in page.links:
            url = urlsplit(href)
            if url.netloc and url.netloc != "interpretive-seo.org":
                continue
            if url.scheme and url.scheme not in ("http","https"):
                continue
            target = url.path or path
            if target not in pages and not (public/target.lstrip("/")).is_file():
                raise ValueError(f"Missing internal destination {path} -> {href}")
            if url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                raise ValueError(f"Missing fragment {path} -> {href}")
    locs = [x.text for x in ET.parse(public / "sitemap.xml").findall(".//{*}loc")]
    if len(locs) != len(pages) or set(locs) != {SITE+p for p in pages}:
        raise ValueError("The sitemap and document registry differ")
    inventory = json.loads((public/"doctrine-index.json").read_text())
    policy = json.loads((public/"ai-governance.json").read_text(encoding="utf8"))
    if policy["inventory"] != SITE+"/doctrine-index.json" or set(inventory["humanSurfaces"]) != set(pages):
        raise ValueError("Policy, inventory and page coverage differ")
    manifest = json.loads((public / "ai-manifest.json").read_text(encoding="utf8"))
    normative = manifest["normativeSeparation"]
    definitions = {SITE + PAGES["definition"][lang]["route"] for lang in LOCALES}
    url_set = {SITE + path for path in pages}
    human_rank = next(row for row in policy["sourcePrecedence"] if row["rank"] == 2)
    if set(human_rank["surfaces"]) != url_set or set(normative["definitionRoutes"]) != definitions or set(normative["nonNormativePages"]) != url_set - definitions:
        raise ValueError("The scope of the machine contracts differs from the bilingual inventory")
    expected_machine = {"/"+p.name for p in (ROOT/"content/governance").iterdir()}
    if not expected_machine <= set(inventory["machineSurfaces"]):
        raise ValueError("A governance source is not reachable through the published inventory")
    if (public / "catalog-example.json").exists() or "/catalog-example.json" in inventory["machineSurfaces"]:
        raise ValueError("The retired case is still published")
    redirect_rules = {tuple(line.split()) for line in (public / "_redirects").read_text().splitlines()}
    for lang, old in (("fr", "/fr/demonstrateur/"), ("en", "/demonstrator/")):
        for alias in (old.rstrip("/"), old):
            if (alias, PAGES["definition"][lang]["route"], "301") not in redirect_rules:
                raise ValueError(f"Missing localized redirect at {alias}")
    for path in inventory["machineSurfaces"]:
        if not (public/path.lstrip("/")).is_file():
            raise ValueError(f"Inventory contains missing resource {path}")
    for path in public.rglob("index.html"):
        route = "/"+path.parent.relative_to(public).as_posix().strip(".")+"/"
        if route.replace("//","/") not in pages:
            raise ValueError(f"Undeclared published page {path}")
    if (public / "definition.html").exists() or not (public / "404.html").is_file():
        raise ValueError("Route shadow or absent 404 document")
    return len(pages)
