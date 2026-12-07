"""Validate the actual served HTML and the relations among routes, languages and projections."""
from __future__ import annotations

import json
import re
import struct
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from site_documents import AUTHOR, PAGUP, LOCALES, PAGES, ROOT, SITE, TERM_ID, TERM_ALIAS


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.main_links = set()
        self.footer_links = set()
        self.resource_paths = []
        self.in_resource_list = False
        self.resource_href = None
        self.path_text = None
        self.in_main = False
        self.in_site_footer = False
        self.alternates = {}
        self.canonical = []
        self.meta = {}
        self.in_title = False
        self.title = ""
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
        if tag == "main":
            self.in_main = True
        if tag == "ul" and self.in_main and "resource-files" in a.get("class", "").split():
            self.in_resource_list = True
        if tag == "a" and self.in_resource_list:
            self.resource_href = a.get("href")
        if tag == "code" and self.resource_href is not None:
            self.path_text = ""
        if tag == "footer" and "site-footer" in a.get("class", "").split():
            self.in_site_footer = True
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "meta" and ("name" in a or "property" in a):
            self.meta[a.get("name", a.get("property"))] = a.get("content")
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1 += 1
        if a.get("id"):
            if a["id"] in self.ids:
                raise ValueError(f'Duplicate fragment {a["id"]}')
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
            if self.in_main:
                self.main_links.add(a["href"])
            if self.in_site_footer:
                self.footer_links.add(a["href"])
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
        if self.path_text is not None:
            self.path_text += data
        if self.in_title:
            self.title += data
        if self.quote_source:
            self.quotations[self.quote_source] += data
        if self.in_graph:
            self.graphs.append(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "code" and self.path_text is not None:
            self.resource_paths.append((self.path_text, self.resource_href))
            self.path_text = None
        if tag == "a":
            self.resource_href = None
        if tag == "ul":
            self.in_resource_list = False
        if tag == "main":
            self.in_main = False
        if tag == "footer":
            self.in_site_footer = False
        if tag == "title":
            self.in_title = False
        if tag == "blockquote":
            self.quote_source = None
        if tag == "script":
            self.in_graph = False


def contains_offer(value):
    if isinstance(value, list):
        return any(contains_offer(child) for child in value)
    if isinstance(value, dict):
        types = value.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if any(t.rsplit("/", 1)[-1] in {"Offer", "AggregateOffer"} for t in types):
            return True
        if {"offers", "itemOffered"} & value.keys():
            return True
        return any(contains_offer(child) for child in value.values())
    return False


def verify_docs():
    public = ROOT / "public"
    pages = {}
    indexable = {}
    titles, descriptions = set(), set()
    for key, doc in PAGES.items():
        # Translations share the document structure and evidence bindings. Wording is reviewed bilingually.
        def evidence(loc):
            return [sorted("eac" if key in {"eac-fr", "eac-en"} else key for key in section.get("sources", [])) for section in loc["sections"]]
        if evidence(doc["en"]) != evidence(doc["fr"]):
            raise ValueError(f"Translation section or source mismatch in {key}")
        translations = {"en": SITE + doc["en"]["route"], "fr": SITE + doc["fr"]["route"],
                        "fr-CA": SITE + doc["fr"]["route"], "x-default": SITE + doc["en"]["route"]}
        for lang, code in LOCALES.items():
            loc = doc[lang]
            path = loc["route"]
            if path in pages or not path.startswith("/") or not path.endswith("/"):
                raise ValueError(f"Duplicate or malformed route {path}")
            date.fromisoformat(loc["modified"])
            html = (public/path.strip("/")/"index.html").read_text(encoding="utf8")
            page = Page(html)
            pages[path] = page
            if PAGES["ai-policy"][lang]["route"] not in page.footer_links:
                raise ValueError(f"Missing localized AI policy in the site footer at {path}")
            if key == "ai-policy":
                contracts = {"/.well-known/ai-governance.json", "/llm-policy.json",
                             "/interpretation-policy.json", "/doctrine-index.json"}
                if not contracts <= page.main_links:
                    raise ValueError(f"Missing AI policy resources in the body of {path}")
                if not {profile["about"][lang] for profile in (AUTHOR, PAGUP)} <= page.main_links:
                    raise ValueError(f"Missing biographical sources for the Pagup example at {path}")
            if (page.lang, page.h1, page.canonical, page.alternates, page.refresh) != (code, 1, [SITE+path], translations, False):
                raise ValueError(f"Language, title, canonical, alternate or refresh mismatch on {path}")
            if page.title != loc["seoTitle"] or page.title in titles or loc["metaDescription"] in descriptions:
                raise ValueError(f"Missing or duplicate editorial metadata at {path}")
            titles.add(page.title)
            descriptions.add(loc["metaDescription"])
            for name in ("description", "og:description", "twitter:description"):
                if page.meta.get(name) != loc["metaDescription"]:
                    raise ValueError(f"{name} differs from the localized text at {path}")
            for name in ("og:title", "twitter:title"):
                if page.meta.get(name) != page.title:
                    raise ValueError(f"{name} differs from the page title at {path}")
            image = f"/assets/og-{lang}-060.png"
            if (page.meta.get("og:image") != SITE + image or page.meta.get("twitter:image") != SITE + image
                    or not page.meta.get("og:image:alt") or page.meta.get("og:image:alt") != page.meta.get("twitter:image:alt")):
                raise ValueError(f"Invalid localized social card at {path}")
            data = (public / image.lstrip("/")).read_bytes()
            if data[:8] != bytes.fromhex("89504e470d0a1a0a") or struct.unpack(">II", data[16:24]) != (1200, 630):
                raise ValueError(f"Invalid PNG card at {path}")
            if (page.meta.get("robots") == "noindex, follow") != (key == "search"):
                raise ValueError(f"Unexpected index directive at {path}")
            if key != "search":
                indexable[SITE + path] = (loc["modified"], translations)
            if len(page.graphs) != 1 or page.graphs[0]["url"] != SITE+path or page.graphs[0]["description"] != loc["summary"]:
                raise ValueError(f"Structured description differs from the page source at {path}")
            graph = page.graphs[0]
            if (graph["dateModified"] != loc["modified"] or graph["about"] != {"@id": TERM_ID} or
                    graph["isPartOf"].get("@type") != "WebSite"):
                raise ValueError(f"Page date, subject or site differs at {path}")
            if key != "home":
                crumbs = graph["breadcrumb"]["itemListElement"]
                if (crumbs[-1]["item"] != SITE + path or crumbs[-1]["name"] != loc["title"] or
                        [c["position"] for c in crumbs] != list(range(1, len(crumbs)+1)) or
                        any(c["item"].removeprefix(SITE) not in page.links for c in crumbs[:-1])):
                    raise ValueError(f"Breadcrumb differs from the visible trail at {path}")
            if page.graphs[0]["author"].get("@id") != AUTHOR["id"]:
                raise ValueError(f"Author identity missing at {path}")
            if key in {"home", "context"}:
                organization = page.graphs[0].get("mentions", {})
                if (organization.get("@id") != PAGUP["id"] or organization.get("founder") != {"@id": AUTHOR["id"]} or
                        not {profile["about"][lang] for profile in (AUTHOR, PAGUP)} <= set(page.links)):
                    raise ValueError(f"Localized author and founder attribution missing at {path}")
            if page.ids & {"offer", "offer-example", "request-controls", "check-case", "specimen-heading"} or contains_offer(page.graphs):
                raise ValueError(f"Commercial example on an explanatory page at {path}")
            definition = PAGES["definition"][lang]
            if key == "home" and page.quotations.get(definition["route"]) != definition["summary"]:
                raise ValueError(f"Home does not quote the canonical definition at {path}")
            if key == "definition" and page.graphs[0].get("mainEntity") != {"@id": TERM_ID}:
                raise ValueError(f"The defining page must identify its term at {path}")
    graph = json.loads((public / "entity-graph.jsonld").read_text(encoding="utf8"))
    entities = {node["@id"]: node for node in graph["@graph"]}
    term = json.loads((public / "interpretive-seo.jsonld").read_text(encoding="utf8"))
    if (entities.get(TERM_ID) != {k:v for k,v in term.items() if k != "@context"} or TERM_ALIAS in entities
            or term.get("sameAs") != {"@id": TERM_ALIAS} or entities[SITE + "/#website"]["about"] != {"@id": TERM_ID}
            or len([n for n in graph["@graph"] if n["@type"] == "DefinedTerm"]) != 1):
        raise ValueError("The term node, alias and dedicated document differ")
    collection = json.loads((public / "datasets.jsonld").read_text(encoding="utf8"))
    if collection["@type"] != "CreativeWork" or len({part["url"] for part in collection["hasPart"]}) != 6:
        raise ValueError("The six policy documents must be identified")
    for part in collection["hasPart"]:
        if part["@type"] != "CreativeWork" or not (public / urlsplit(part["url"]).path.lstrip("/")).is_file():
            raise ValueError("Missing policy document")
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
    entries = ET.parse(public / "sitemap.xml").getroot()
    actual = {row.findtext("{*}loc"): (row.findtext("{*}lastmod"),
              {a.attrib["hreflang"]: a.attrib["href"] for a in row.findall("{*}link")}) for row in entries}
    if len(entries) != len(indexable) or actual != indexable:
        raise ValueError("Sitemap language pairs, dates or indexability differ")
    inventory = json.loads((public/"doctrine-index.json").read_text())
    policy = json.loads((public/"ai-governance.json").read_text(encoding="utf8"))
    if policy["inventory"] != SITE+"/doctrine-index.json" or set(inventory["humanSurfaces"]) != set(pages):
        raise ValueError("Policy, inventory and page coverage differ")
    manifest = json.loads((public / "ai-manifest.json").read_text(encoding="utf8"))
    entrypoint = urlsplit(manifest["entrypoints"]["wellKnownAIGovernance"]).path
    file_paths = sorted([entrypoint, *inventory["machineSurfaces"]])
    full_export = (public / "llms-full.txt").read_text(encoding="utf-8")
    for lang in LOCALES:
        guide = PAGES["ai-policy"][lang]
        if sorted(pages[guide["route"]].resource_paths) != [(path, path) for path in file_paths]:
            raise ValueError(f"Visible governance paths must link to the matching inventory files at {guide['route']}")
        policy_text = full_export.partition(f"\n\n# {guide['title']}\n\n")[2].split("\n\n# ", 1)[0]
        markdown_paths = re.findall(r"\[`([^`\n]+)`\]\(([^)\n]+)\)", policy_text)
        if sorted(markdown_paths) != [(path, SITE + path) for path in file_paths]:
            raise ValueError(f"Markdown governance paths differ from the public inventory in {lang}")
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
    if any(len(rule) != 3 or not rule[0].startswith("/") or rule[0].startswith("//") for rule in redirect_rules):
        raise ValueError("Pages _redirects requires a path as its source. Configure host redirects in Bulk Redirects.")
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
    fallback = Page((public / "404.html").read_text(encoding="utf8"))
    if not {PAGES["ai-policy"][lang]["route"] for lang in LOCALES} <= fallback.footer_links:
        raise ValueError("The bilingual 404 footer must link to both AI policy pages")
    general_headers = (public / "_headers").read_text(encoding="utf8").split("\n\n", 1)[0]
    links = [line.strip() for line in general_headers.splitlines() if line.strip().startswith("Link:")]
    for relation in ('</.well-known/ai-governance.json>; rel="describedby"', '</doctrine-index.json>; rel="index"'):
        if not any(relation in line for line in links):
            raise ValueError(f"Missing HTTP Link relation for governance discovery: {relation}")
    return len(pages)
