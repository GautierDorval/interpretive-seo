# Editorial sources

Each file in `pages/` represents one document with an explicit English and Canadian French route. Edit its title, summary, sections, references and related document identifiers. The page identifier remains stable across languages. `sources.json` contains reference records. `catalog-example.json` defines the fictional archival inventory independently of the website’s real entities.

Run `python scripts/build_artifacts.py` and `python scripts/verify_consistency.py` at the repository root. The build writes both the root compatibility surfaces and the published files in `public/`. The sitemap and language links use the same registered pages. The deploy build can also record the exact Git revision after checkout.

Change `VERSION` and add a dated changelog entry when the definition or its exclusions change. Set the documentation edition in `edition.json`. Keep historical editions, external identifiers and the component rights of cited works intact.
