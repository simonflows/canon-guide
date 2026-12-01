"""Check and package the public allowlist. Uses only Python's standard library."""

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urljoin, urlsplit


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://example.github.io"
PREFIX = "/canon-guide/"
PAGES = {"index.html": PREFIX, "technical.html": PREFIX + "technical.html", "404.html": PREFIX + "wrong/nested/url"}
PUBLIC = (
    *PAGES,
    ".nojekyll",
    "assets/site.css",
    "assets/onest-cyrillic.woff2",
    "assets/onest-latin.woff2",
    "assets/Onest-OFL.txt",
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = []
        self.tags = Counter()
        self.references = []
        self.language = None

    def handle_starttag(self, tag, attributes):
        self.tags[tag] += 1
        attrs = dict(attributes)
        if tag == "html":
            self.language = attrs.get("lang")
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        for attr in ("href", "src"):
            if attr in attrs:
                self.links.append((tag, attrs[attr]))
        for attr in ("aria-labelledby", "aria-describedby"):
            if attr in attrs:
                self.references.extend(attrs[attr].split())
        if tag == "img" and "alt" not in attrs:
            raise ValueError("Every image must have an alt attribute")


def follow(base, raw, tag, pages):
    source = urlsplit(raw)
    target = urlsplit(urljoin(ORIGIN + base, raw))
    if source.scheme or source.netloc:
        if tag == "a" and raw == "https://canon.midis.ru/":
            return
        raise ValueError(f"Unexpected external URL {raw}")
    if tag != "404-link" and raw.startswith("/"):
        raise ValueError(f"Expected a relative resource or link: {raw}")
    if not target.path.startswith(PREFIX):
        raise ValueError(f"URL escapes the project prefix: {raw}")
    path = unquote(target.path.removeprefix(PREFIX)) or "index.html"
    if path not in PUBLIC:
        raise ValueError(f"Missing public target {raw}")
    if target.fragment and unquote(target.fragment) not in pages[path].ids:
        raise ValueError(f"Missing fragment {raw}")


def check():
    for path in PUBLIC:
        file = ROOT / path
        if not file.is_file() or file.is_symlink():
            raise ValueError(f"Missing or unsafe public file: {path}")
    if (ROOT / ".nojekyll").stat().st_size != 0:
        raise ValueError(".nojekyll must be empty")

    pages = {}
    for page_name in PAGES:
        page = pages[page_name] = Page()
        page.feed((ROOT / page_name).read_text(encoding="utf-8"))
        page.close()
        if page.language != "ru" or page.tags["main"] != 1 or page.tags["h1"] != 1 or page.tags["title"] != 1:
            raise ValueError(f"Invalid language or landmarks in {page_name}")
        if page.tags["script"]:
            raise ValueError(f"The public guide is static: {page_name}")
        duplicates = [node for node, count in page.ids.items() if count > 1]
        if duplicates or set(page.references) - page.ids.keys():
            raise ValueError(f"Invalid IDs or accessible references in {page_name}")

    for page_name, base in PAGES.items():
        for tag, link in pages[page_name].links:
            follow(base, link, "404-link" if page_name == "404.html" and tag == "a" else tag, pages)

    css = (ROOT / "assets/site.css").read_text(encoding="utf-8")
    for asset in re.findall(r'url\(["\']?([^\s"\')]+)["\']?\)', css):
        follow(PREFIX + "assets/site.css", asset, "css", pages)


def package(output):
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError(f"Output must be an empty folder: {output}")
    for path in PUBLIC:
        destination = output / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Copy the checked public files into an empty folder")
    args = parser.parse_args()
    try:
        check()
        if args.output:
            package(args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Site check failed: {error}\n")
    print("Site check passed: paths, fragments, asset boundary and basic accessible structure")
