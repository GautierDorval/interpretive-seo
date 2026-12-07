#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List
from check_documentation import verify_docs
from build_artifacts import HUMAN_FILES, page_file, read_release_date

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    'README.md','CHANGELOG.md','CITATION.cff','TERMS.md','links.json','ai-manifest.json','llms.txt','llms-full.txt','humans.txt',
    'ai-governance.json','interpretation-policy.json','response-legitimacy.json','anti-plausibility.json','output-constraints.json','qlayer.json',
    'interpretive-seo.jsonld','entity-graph.jsonld','datasets.jsonld','llm-policy.json','readme.llm.txt','llm-guidelines.md','dualweb-index.md',
    '.well-known/ai-governance.json','well-known/ai-governance.json','public/.well-known/ai-governance.json','public/well-known/ai-governance.json',
    'doctrine-index.json','governance-fingerprint.json','public/doctrine-index.json','public/governance-fingerprint.json','public/_headers','public/_redirects','_headers','_redirects',
    'public/llms.txt','public/llms-full.txt','public/humans.txt','version.json','content/edition.json'
]
HUMAN_PAGES = [page_file(route) for route in HUMAN_FILES]
REQUIRED.extend(HUMAN_PAGES + ['public/' + rel for rel in HUMAN_PAGES])
JSON_FILES = [
    'links.json','ai-manifest.json','ai-governance.json','interpretation-policy.json','response-legitimacy.json','anti-plausibility.json','output-constraints.json','qlayer.json',
    'interpretive-seo.jsonld','entity-graph.jsonld','datasets.jsonld','llm-policy.json','doctrine-index.json','governance-fingerprint.json','version.json','content/edition.json',
    '.well-known/ai-governance.json','well-known/ai-governance.json','public/.well-known/ai-governance.json','public/well-known/ai-governance.json'
]

def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding='utf-8')


def fail(errors: List[str]) -> int:
    for e in errors:
        print(f'[FAIL] {e}')
    return 1


def main() -> int:
    errors: List[str] = []
    version_v = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    version = version_v[1:] if version_v.startswith('v') else version_v
    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            errors.append(f'Missing required file: {rel}')
    for rel in JSON_FILES:
        try:
            json.loads(read(rel))
        except Exception as e:
            errors.append(f'Invalid JSON in {rel}: {e}')
    if errors:
        return fail(errors)
    for rel in ['links.json','ai-manifest.json','ai-governance.json','interpretation-policy.json','response-legitimacy.json','anti-plausibility.json','output-constraints.json','qlayer.json']:
        root_text = read(rel)
        for mirror in [f'public/{rel}', f'.well-known/{rel}', f'well-known/{rel}', f'public/.well-known/{rel}', f'public/well-known/{rel}']:
            if read(mirror) != root_text:
                errors.append(f'Drift detected between {rel} and {mirror}')
    # public/ is a byte-for-byte mirror of the served root files (llms*.txt, pages, governance files, assets).
    for path in sorted((ROOT / 'public').rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT / 'public').as_posix()
        if not (ROOT / rel).is_file():
            errors.append(f'public/{rel} has no root source file')
        elif path.read_bytes() != (ROOT / rel).read_bytes():
            errors.append(f'Drift detected between {rel} and public/{rel}')
    for rel in ['doctrine-index.json', 'governance-fingerprint.json']:
        if json.loads(read(rel)).get('version') != version:
            errors.append(f'{rel} version must be {version}')
    for rel in HUMAN_PAGES:
        if read(rel) != read('public/' + rel):
            errors.append(f'Published HTML differs from {rel}')
        for found in re.findall(r'"version":\s*"([^"]+)"', read(rel)):
            if found != version:
                errors.append(f'{rel} JSON-LD version {found} must be {version}')
    version_checks = ['README.md','CHANGELOG.md','CITATION.cff','links.json','ai-manifest.json','llms.txt','llms-full.txt','humans.txt','ai-governance.json','public/index.html','public/fr/index.html']
    for rel in version_checks:
        txt = read(rel)
        if version not in txt and version_v not in txt:
            errors.append(f'Version {version} / {version_v} missing from {rel}')
    release_date = read_release_date(version)
    edition = json.loads(read('content/edition.json'))
    stamp = json.loads(read('version.json'))
    for field, expected in (
        ('conceptVersion', version),
        ('documentationEdition', edition['edition']),
        ('editionDate', edition['date']),
    ):
        if stamp.get(field) != expected:
            errors.append(f'version.json {field} must be {expected}')
    for rel, date_line in (
        ('humans.txt', f'Release date: {release_date}'),
        ('CITATION.cff', f'date-released: "{release_date}"'),
    ):
        if date_line not in read(rel).splitlines():
            errors.append(f'{rel} must declare the concept release date {release_date}')
    for rel in HUMAN_PAGES:
        txt = read(rel)
        if 'interpretive-governance.org' not in txt:
            errors.append(f'{rel} must mention interpretive-governance.org')
        if 'inferenslab.org' not in txt:
            errors.append(f'{rel} must mention inferenslab.org')
    if 'plausibility is not authorization' not in read('anti-plausibility.json'):
        errors.append('anti-plausibility.json missing core rule')
    if errors:
        return fail(errors)
    count = verify_docs()
    print(f'[OK] Consistency checks passed for {version_v} and {count} bilingual routes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
