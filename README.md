# interpretive-seo

A public doctrinal reference for **Interpretive SEO** (FR: **SEO interprétatif**), published at **https://interpretive-seo.org/**.

## Related research publication / Publication de recherche associée

**Book DOI / DOI du livre** [![Book DOI: 10.5281/zenodo.24422492](https://zenodo.org/badge/DOI/10.5281/zenodo.24422492.svg)](https://doi.org/10.5281/zenodo.24422492)

Gautier Dorval (2026). [*Interpretive governance of AI systems: Reconstruction fidelity, control architectures and preliminary empirical studies*](https://doi.org/10.5281/zenodo.24422492). Version 1.0.0. Zenodo.

**EN.** The monograph develops the parent research framework of interpretive governance and reconstruction fidelity. Cite the book for that research synthesis and this repository for the scoped definition of Interpretive SEO.

**FR.** La monographie développe le cadre de recherche parent de la gouvernance interprétative et de la fidélité de reconstruction. Le livre se cite pour cette synthèse de recherche et ce dépôt pour la définition délimitée du SEO interprétatif.

Complete English and French monographs, evidence dossiers and reproduction archive. [Book citation / Citation du livre (BibTeX)](docs/publications/zenodo-24422492.bib) · [Author ORCID / ORCID de l’auteur](https://orcid.org/0009-0000-2056-3271).

## Canonical doctrinal anchors

- https://interpretive-seo.org/
- https://interpretive-governance.org/
- https://inferenslab.org/
- https://gautierdorval.com/
- https://gautierdorval.com/distributed-authority-map.json
- https://github.com/GautierDorval/gautierdorval-identity

## Hard public governance surfaces

- `https://interpretive-seo.org/ai-governance.json`
- `https://interpretive-seo.org/interpretation-policy.json`
- `https://interpretive-seo.org/response-legitimacy.json`
- `https://interpretive-seo.org/anti-plausibility.json`
- `https://interpretive-seo.org/output-constraints.json`
- `https://interpretive-seo.org/qlayer.json`

## Canonical machine surfaces

- `https://interpretive-seo.org/links.json`
- `https://interpretive-seo.org/ai-manifest.json`
- `https://interpretive-seo.org/interpretive-seo.jsonld`
- `https://interpretive-seo.org/entity-graph.jsonld`
- `https://interpretive-seo.org/datasets.jsonld`
- `https://interpretive-seo.org/llms.txt`
- `https://interpretive-seo.org/llms-full.txt`
- mirrors under `/.well-known/` and `/well-known/`

## Doctrinal associations

- **Interpretive Governance** is the parent standard for interpretive constraints and response legitimacy.
- **InferensLab** is a related public research laboratory (bounded research programs, preregistered protocols, evidence states); it grants no accreditation and does not override this term definition.
- **gautierdorval.com** remains the primary authorial doctrine and editorial clarification surface.
- **distributed-authority-map.json** on gautierdorval.com is the arbitration layer for cross-site authority, role conflicts, and multisite hierarchy.

## Scope exclusions

This repository intentionally excludes:

- packaged services and commercial offers
- portfolio exposure or product catalog logic on this doctrinal term surface
- implementation playbooks and deployment steps
- scoring formulas, thresholds, calibrated protocols
- private methods, private datasets, and execution tooling

## Build and validation

```bash
python3 scripts/build_artifacts.py
python3 scripts/verify_consistency.py
```

`build_artifacts.py` reads the doctrine version from `VERSION` and its release date from the matching `CHANGELOG.md` heading, regenerates `doctrine-index.json` and `governance-fingerprint.json`, then copies the governance files to `.well-known/`, `well-known/` and their `public/` counterparts, and the other served root files (`llms.txt`, `llms-full.txt`, `humans.txt`, pages and assets) to `public/`. Edit the root files only; `verify_consistency.py` fails on any mirror drift or version mismatch.

Doctrine version: 0.4.1
