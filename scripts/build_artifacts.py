#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from document_exports import export_documents, project_graphs, write
from site_documents import LOCALES, PAGES, render

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://interpretive-seo.org"

GOV_FILES = [
    "ai-governance.json",
    "interpretation-policy.json",
    "response-legitimacy.json",
    "anti-plausibility.json",
    "output-constraints.json",
    "qlayer.json",
    "links.json",
    "ai-manifest.json",
    "interpretive-seo.jsonld",
    "entity-graph.jsonld",
    "datasets.jsonld",
    "llm-policy.json",
]

GENERATED_FILES = [
    "doctrine-index.json",
    "governance-fingerprint.json",
]

HUMAN_FILES = [doc[lang]["route"] for doc in PAGES.values() for lang in LOCALES]

# Served root files that are copied verbatim under public/ (in addition to
# GOV_FILES, GENERATED_FILES, the HUMAN_FILES pages and assets/).
PUBLIC_STATIC_FILES = [
    "llms.txt",
    "llms-full.txt",
    "humans.txt",
    "robots.txt",
    "sitemap.xml",
    "_headers",
    "_redirects",
    "404.html",
    "definition.md",
    "dualweb-index.md",
    "llm-guidelines.md",
    "readme.llm.txt",
    "references.bib",
    "version.json",
    "favicon.svg",
    "styles.css",
]


def read_bytes(rel: str) -> bytes:
    return (ROOT / rel).read_bytes()


def read_version() -> str:
    """Doctrine version, read from the VERSION file (single source)."""
    raw = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    return raw[1:] if raw.startswith("v") else raw


def read_release_date(version: str) -> str:
    """Release date of `version`, read from its CHANGELOG.md heading."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    match = re.search(
        rf"^## v{re.escape(version)} \S+ (\d{{4}}-\d{{2}}-\d{{2}})\s*$",
        changelog,
        re.MULTILINE,
    )
    if not match:
        raise SystemExit(f"CHANGELOG.md has no dated heading for v{version}")
    return match.group(1)


def write_json(rel: str, data: dict) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def copy_file(rel: str, target: str) -> None:
    path = ROOT / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(read_bytes(rel))


def page_file(route: str) -> str:
    stripped = route.strip("/")
    return f"{stripped}/index.html" if stripped else "index.html"


def public_mirror_files() -> list[str]:
    assets = sorted(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "assets").rglob("*")
        if p.is_file()
    )
    return PUBLIC_STATIC_FILES + [page_file(route) for route in HUMAN_FILES] + assets


def sync_mirrors() -> None:
    for rel in GOV_FILES + GENERATED_FILES:
        for target in [
            f".well-known/{rel}",
            f"well-known/{rel}",
            f"public/{rel}",
            f"public/.well-known/{rel}",
            f"public/well-known/{rel}",
        ]:
            copy_file(rel, target)
    for rel in public_mirror_files():
        copy_file(rel, f"public/{rel}")


def build_fingerprint(version: str, generated: str) -> dict:
    h = hashlib.sha256()
    for rel in GOV_FILES + ["llms.txt", "llms-full.txt", "humans.txt"]:
        h.update(read_bytes(rel))
    return {
        "site": SITE,
        "generatedAt": generated,
        "version": version,
        "sha256": h.hexdigest(),
        "inputs": GOV_FILES + ["llms.txt", "llms-full.txt", "humans.txt"],
    }


def main() -> None:
    version = read_version()
    generated = read_release_date(version)
    edition = json.loads(read_bytes("content/edition.json"))
    edition_date = date.fromisoformat(edition["date"])
    edition_number = re.escape(edition_date.strftime("%Y.%m.%d")) + r"\.[1-9]\d*"
    if edition_date < date.fromisoformat(generated) or not re.fullmatch(edition_number, edition["edition"]):
        raise ValueError("The documentary edition must match its date and cannot predate the concept release")
    if edition["date"] != generated:
        heading = f"## Documentation {edition['edition']}"
        if heading not in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
            raise ValueError("The documentary revision needs its own changelog entry")

    def contract(rel: str):
        return json.loads(read_bytes("content/governance/" + rel))

    graph_files = {"interpretive-seo.jsonld", "entity-graph.jsonld"}
    for rel in GOV_FILES:
        if rel in graph_files:
            continue
        data = contract(rel)
        if rel in ("ai-manifest.json", "links.json", "llm-policy.json"):
            date_key = {
                "ai-manifest.json": "releaseDate",
                "links.json": "date",
                "llm-policy.json": "generatedAt",
            }[rel]
            data.update({"version": version, date_key: generated})
        elif rel != "datasets.jsonld":
            data.update({"doctrineVersion": version, "generatedAt": generated})
        if rel == "ai-governance.json":
            data["generatedAt"] = edition["date"]
            human_rank = next(row for row in data["sourcePrecedence"] if row["rank"] == 2)
            human_rank["surfaces"] = [SITE + path for path in HUMAN_FILES]
        if rel == "ai-manifest.json":
            definition_urls = [SITE + PAGES["definition"][lang]["route"] for lang in LOCALES]
            separation = data["normativeSeparation"]
            separation["definitionRoutes"] = definition_urls
            separation["nonNormativePages"] = [SITE + path for path in HUMAN_FILES if SITE + path not in definition_urls]
        write_json(rel, data)
    project_graphs(contract, write_json, version, generated)
    for key, doc in PAGES.items():
        for lang in LOCALES:
            write(
                page_file(doc[lang]["route"]),
                render(key, lang, version, edition["edition"]),
            )
    machine = (
        GOV_FILES
        + GENERATED_FILES
        + [
            "llms.txt",
            "llms-full.txt",
            "humans.txt",
            "definition.md",
            "dualweb-index.md",
            "llm-guidelines.md",
            "readme.llm.txt",
            "references.bib",
            "version.json",
        ]
    )
    export_documents(version, edition, machine, concept_release_date=generated)
    inventory = {
        "site": SITE,
        "generatedAt": edition["date"],
        "version": version,
        "documentationEdition": edition["edition"],
        "humanSurfaces": HUMAN_FILES,
        "machineSurfaces": ["/" + name for name in machine],
    }
    stamp = {
        "conceptVersion": version,
        "documentationEdition": edition["edition"],
        "editionDate": edition["date"],
    }
    content = hashlib.sha256()
    for file in sorted(p for p in (ROOT / "content").rglob("*") if p.suffix in {".json", ".jsonld"}):
        content.update(
            file.relative_to(ROOT).as_posix().encode() + b"\0" + file.read_bytes()
        )
    stamp["editorialSha256"] = content.hexdigest()
    if "--deployment" in sys.argv:
        sha = os.environ.get("CF_PAGES_COMMIT_SHA", "")
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise SystemExit(
                "Deployment metadata requires the exact Pages source commit"
            )
        stamp["sourceCommit"] = sha
    write_json("version.json", stamp)
    write_json("doctrine-index.json", inventory)
    write_json("governance-fingerprint.json", build_fingerprint(version, edition["date"]))
    sync_mirrors()


if __name__ == "__main__":
    main()
