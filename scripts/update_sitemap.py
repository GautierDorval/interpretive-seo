"""Compatibility entry point for regenerating the sitemap from the page registry."""

from document_exports import sitemap, write


if __name__ == "__main__":
    xml = sitemap()
    for path in ("sitemap.xml", "public/sitemap.xml"):
        write(path, xml)
