"""Check and package the public allowlist. Uses only Python's standard library."""

import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://example.github.io"
PREFIX = "/canon-guide/"
PAGES = {
    "index.html": PREFIX,
    "technical.html": PREFIX + "technical.html",
    "visual.html": PREFIX + "visual.html",
    "404.html": PREFIX + "wrong/nested/url",
}
GUIDE_PAGES = PAGES.keys() - {"404.html"}
PUBLIC = (
    *PAGES,
    ".nojekyll",
    "assets/favicon.svg",
    "assets/guide.js",
    "assets/site.css",
    "assets/visual.css",
    "assets/canon-contours.svg",
    "assets/topography.svg",
    "assets/onest-cyrillic.woff2",
    "assets/onest-latin.woff2",
    "assets/Onest-OFL.txt",
    "assets/jetbrains-mono-cyrillic.woff2",
    "assets/jetbrains-mono-latin.woff2",
    "assets/JetBrains-Mono-OFL.txt",
)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.links = []
        self.tags = Counter()
        self.references = []
        self.language = None
        self.modes = []
        self.detailed_sections = 0
        self.favicons = []
        self.guide_nav = []
        self.inside_guide_nav = False

    def handle_starttag(self, tag, attributes):
        self.tags[tag] += 1
        attrs = dict(attributes)
        if tag == "html":
            self.language = attrs.get("lang")
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag == "input" and attrs.get("type") == "radio" and attrs.get("name") == "reading-mode":
            self.modes.append((attrs.get("id"), attrs.get("value"), "checked" in attrs))
        if "data-detailed" in attrs:
            self.detailed_sections += 1
        if tag == "link" and attrs.get("rel") == "icon":
            self.favicons.append(attrs.get("href"))
        if tag == "nav":
            self.inside_guide_nav = "page-nav" in attrs.get("class", "").split()
        if tag == "a" and self.inside_guide_nav:
            self.guide_nav.append((attrs.get("href"), attrs.get("aria-current")))
        for attr in ("href", "src"):
            if attr in attrs:
                self.links.append((tag, attrs[attr]))
        for attr in ("aria-labelledby", "aria-describedby"):
            if attr in attrs:
                self.references.extend(attrs[attr].split())
        if tag == "img" and "alt" not in attrs:
            raise ValueError("Every image must have an alt attribute")

    def handle_endtag(self, tag):
        if tag == "nav":
            self.inside_guide_nav = False


def follow(base, raw, tag, pages):
    source = urlsplit(raw)
    target = urlsplit(urljoin(ORIGIN + base, raw))
    if source.scheme or source.netloc:
        if tag == "a" and raw == "https://canon.midis.ru/":
            return
        raise ValueError(f"Unexpected external URL {raw}")
    if not tag.startswith("404-") and raw.startswith("/"):
        raise ValueError(f"Expected a relative resource or link: {raw}")
    if not target.path.startswith(PREFIX):
        raise ValueError(f"URL escapes the project prefix: {raw}")
    path = unquote(target.path.removeprefix(PREFIX)) or "index.html"
    if path not in PUBLIC:
        raise ValueError(f"Missing public target {raw}")
    if target.fragment:
        if path.endswith(".svg"):
            ids = {element.get("id") for element in ElementTree.parse(ROOT / path).iter()}
        else:
            ids = pages[path].ids if path in pages else set()
        if unquote(target.fragment) not in ids:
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
        scripts = [url for tag, url in page.links if tag == "script"]
        if page_name in GUIDE_PAGES:
            expected_nav = sorted(
                ("./" + name, "page" if name == page_name else None)
                for name in GUIDE_PAGES
            )
            if sorted(page.guide_nav, key=lambda link: link[0] or "") != expected_nav:
                raise ValueError(f"Incomplete page navigation or invalid current page: {page_name}")
            expected_modes = [("mode-brief", "brief", True), ("mode-detailed", "detailed", False)]
            if page.modes != expected_modes or page.detailed_sections < 3:
                raise ValueError(f"Missing reading modes or detailed content: {page_name}")
            if page.tags["script"] != 1 or scripts != ["./assets/guide.js"]:
                raise ValueError(f"Unexpected script in {page_name}")
            if page.favicons != ["./assets/favicon.svg"]:
                raise ValueError(f"Missing local favicon: {page_name}")
        else:
            if page.tags["script"]:
                raise ValueError("The error page must work without scripts")
            if page.favicons != [PREFIX + "assets/favicon.svg"]:
                raise ValueError("Missing favicon for nested error paths")
        duplicates = [node for node, count in page.ids.items() if count > 1]
        if duplicates or set(page.references) - page.ids.keys():
            raise ValueError(f"Invalid IDs or accessible references in {page_name}")

    for page_name, base in PAGES.items():
        for tag, link in pages[page_name].links:
            follow(base, link, "404-link" if page_name == "404.html" else tag, pages)

    for file, base, tag in (
        ("assets/site.css", PREFIX + "assets/site.css", "css"),
        ("assets/visual.css", PREFIX + "assets/visual.css", "css"),
        ("404.html", PAGES["404.html"], "404-css"),
    ):
        css = (ROOT / file).read_text(encoding="utf-8")
        for asset in re.findall(r'url\(["\']?([^\s"\')]+)["\']?\)', css):
            follow(base, asset, tag, pages)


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
