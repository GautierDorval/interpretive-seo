# Editorial sources

Each file in `pages/` represents one document with an explicit English and Canadian French route. Edit its title, summary, sections, references and related document identifiers. The page identifier remains stable across languages. `sources.json` contains reference records. The home page quotes the summary of the localized definition and links to its annotated sections. Edit that definition to update both surfaces.

Run `python scripts/build_artifacts.py` and `python scripts/verify_consistency.py` at the repository root. The build writes both the root compatibility surfaces and the published files in `public/`. The sitemap and language links use the same registered pages. The deploy build can also record the exact Git revision after checkout.

Change `VERSION` and add a dated changelog entry when the definition or its exclusions change. Set the documentation edition in `edition.json`. Keep historical editions, external identifiers and the component rights of cited works intact.

## Versioned normative content

Sections can link to local machine documents through `resources`. Each item provides a root-relative `path` and a localized `label`. For a bilingual directory, declare each path once in the document’s `resourceGroups` with its English and French labels, then select the group with `resourceGroup` in each translation. HTML and Markdown show the literal path and use it as the link destination. The AI policy’s directory is checked against the published inventory.

The concept ledger is `content/normative-history.json`. For 0.5.0, `scripts/normative_history.py` reads the summary and the ordered paragraph arrays of the five definition sections from the published source `c0a4d18ed34ea2325cb3b9b638febd659aea387a`. For later editions, each language contributes its summary and the ordered paragraphs of the sections marked `formulation`, `objects` and `scope`. Links, headings, illustrations, tables, metadata and navigation fall outside these hashes. Changes to their wording can receive a documentary revision in the form YYYY.MM.DD.N.

The recipe parses JSON before hashing. The canonical JSON serializer sorts object keys, preserves array order and Unicode code points, writes UTF-8 without a BOM, and uses no inter-token whitespace or trailing newline. Line endings in source formatting are immaterial. Embedded line breaks and typographically distinct characters remain significant. SHA-256 is computed per language and over the object keyed by both languages. A release adds one entry and a dated changelog section. A retained entry must match the target branch or the previous push commit. To check locally, run `python scripts/normative_history.py --base <full-base-sha>` with full history.

`researchContext` (or `research_context` in the snake-case links document) names the InferensLab research website. The earlier publicResearchLaboratory and public_research_laboratory keys remain deprecated URL aliases. Read documentCollection for the policy collection. The older datasetDeclaration URL remains a compatibility alias. /datasets.jsonld and its historical identifier retain their addresses.

## Production mirror

Publish path redirects in the generated `_redirects` file. Cloudflare manages the production hostname separately with a Bulk Redirect. The planned 301 entry maps `interpretive-seo.pages.dev/` to `https://interpretive-seo.org/`. Enable subpath matching, preserve the path suffix and the query string, and keep subdomain matching disabled. Commit and branch preview hosts must continue to serve their own pages. Verify the apex, a French definition, a JSON document and a query string on the mirror after activation. [Cloudflare configuration guide](https://developers.cloudflare.com/pages/how-to/redirect-to-custom-domain/)
