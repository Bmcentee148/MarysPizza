#!/usr/bin/env python3
"""Step 2 of the build: generate pages, fill placeholders, validate, write dist/.

Usage (from the repo root or anywhere):  cd src && python3 build.py

dist/ is wiped and rebuilt every time; never edit it by hand. Netlify runs this
same command on every push (see netlify.toml) and publishes dist/.
Standard library only, no installs needed.
"""
import os
import re
from datetime import date
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from make_pages import PAGES, make_pages, between

SRC = Path(__file__).resolve().parent
DIST = SRC.parent / "dist"

# Shared text placeholders. Write __NAME__ in any page or in the template and
# it is replaced with the value here, so a value changes in one place.
# Any value containing "TODO" prints a NOTE on every build until it's filled in.
TEXT = {
    "__ORDER_URL__": "https://maryspizza.hungerrush.com/Order/OrderType",
    # OpenTable pages (Farmingdale takes reservations by phone only)
    "__RESERVE_SPEONK__": "https://www.opentable.com/r/marys-pizza-and-pasta-speonk",
    "__RESERVE_ISLIP__": "https://www.opentable.com/r/marys-pizza-and-restaurant-islip-terrace",
}

# Pages that are linked to but not built yet (e.g. "/about/"). Links to these
# don't fail the build. Keep empty unless you're adding a page in stages.
PLANNED = set()

TOKEN_RE = re.compile(r"__[A-Z0-9]+(?:_[A-Z0-9]+)*__")


class PageScan(HTMLParser):
    """Collects what the checks need: ids, links, assets, scripts, canonicals."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []        # (tag, attr, value, attrs-dict)
        self.canonicals = []
        self.og = {}          # og:* meta property -> list of content values
        self.imgs_without_alt = []
        self.forms = []
        self.hidden_inputs = []
        self.mains = 0
        self._in = None
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        for attr in ("href", "src"):
            if a.get(attr) is not None:
                self.refs.append((tag, attr, a[attr], a))
        # srcset: "url 480w, url 800w" -> check every listed file, like src
        for part in (a.get("srcset") or "").split(","):
            if part.strip():
                self.refs.append((tag, "srcset", part.split()[0], a))
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "meta" and (a.get("property") or "").startswith("og:"):
            self.og.setdefault(a["property"], []).append(a.get("content") or "")
        if tag == "img" and not a.get("alt"):
            self.imgs_without_alt.append(a.get("src"))
        if tag == "form":
            self.forms.append(a)
        if tag == "input" and a.get("type") == "hidden":
            self.hidden_inputs.append(a)
        if tag == "main":
            self.mains += 1
        if tag in ("script", "style"):
            self._in = tag

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._in = None

    def handle_data(self, data):
        if self._in == "script":
            self.scripts.append(data)
        elif self._in == "style":
            self.styles.append(data)


def url_for(name):
    return "/" if name == "index" else f"/{name}/"


def out_path(name):
    # Clean URLs: /catering-menu/ is served from dist/catering-menu/index.html.
    # index.html (and a future 404.html) stay at the root.
    if name in ("index", "404"):
        return DIST / f"{name}.html"
    return DIST / name / "index.html"


def exists_exact_case(path):
    """True if path exists with exactly this capitalization (Netlify is case-sensitive,
    a Mac's disk usually isn't, so a plain exists() would hide mistakes)."""
    path = path.resolve()
    try:
        rel = path.relative_to(DIST.resolve())
    except ValueError:
        return False
    cur = DIST.resolve()
    for part in rel.parts:
        if not cur.is_dir() or part not in {p.name for p in cur.iterdir()}:
            return False
        cur = cur / part
    return cur.is_file()


def check_page(name, html, scans, site_url, og_base, errors, notes):
    scan = scans[name]
    where = url_for(name)

    def err(msg):
        errors.append(f"{where}: {msg}")

    for token in sorted(set(TOKEN_RE.findall(html))):
        err(f"unreplaced placeholder {token} (add it to TEXT in build.py?)")

    # canonical: exactly one, absolute, self-referencing
    if PAGES.get(name, {}).get("noindex"):
        if scan.canonicals:
            err(f"noindex page shouldn't have a canonical, found {scan.canonicals!r}")
    else:
        expected = site_url.rstrip("/") + where
        if scan.canonicals != [expected]:
            err(f"canonical should be exactly [{expected!r}], found {scan.canonicals!r}")

    # link preview tags: one of each, matching the page's title, description and canonical,
    # and an og:image that is an absolute URL to a file in the build
    og = {k: v[0] for k, v in scan.og.items() if len(v) == 1}
    for k, v in scan.og.items():
        if len(v) != 1:
            err(f"expected exactly one {k}, found {len(v)}")
    title = html.split("<title>", 1)[1].split("</title>", 1)[0] if "<title>" in html else None
    desc = re.search(r'<meta name="description" content="([^"]*)"', html)
    import html as _html
    if _html.unescape(title or "") != og.get("og:title"):
        err(f"og:title {og.get('og:title')!r} should match the <title>")
    if not desc or _html.unescape(desc.group(1)) != og.get("og:description"):
        err("og:description should match the meta description")
    if not PAGES.get(name, {}).get("noindex") and og.get("og:url") != og_base + where:
        err(f"og:url should be {og_base + where!r}, found {og.get('og:url')!r}")
    img = og.get("og:image", "")
    if not img.startswith(og_base + "/assets/images/og/"):
        err(f"og:image should be an absolute URL under {og_base}/assets/images/og/, found {img!r}")
    elif not exists_exact_case(DIST / img[len(og_base) + 1:]):
        err(f"og:image file not found (check the name and capitalization): {img!r}")

    if scan.mains != 1:
        err(f"expected exactly one <main>, found {scan.mains}")

    for src in scan.imgs_without_alt:
        err(f"<img src={src!r}> is missing alt text")

    # every link / asset reference in markup and CSS
    refs = [(tag, attr, value, a) for tag, attr, value, a in scan.refs]
    for css in scan.styles + re.findall(r'style="([^"]*)"', html):
        for value in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css):
            refs.append(("css", "url", value, {}))
    # internal page URLs written as strings in JS (e.g. LOCATIONS menu URLs)
    for js in scan.scripts:
        for value in re.findall(r"['\"](/[\w./#-]*)['\"]", js):
            refs.append(("script", "string", value, {}))
        for value in re.findall(r"['\"]([^'\"\s]+\.html)['\"]", js):
            err(f"script references {value!r}: link to clean URLs like /page/, not .html files")

    placeholders = 0
    for tag, attr, value, a in refs:
        value = value.strip()
        if value.startswith(("http://", "https://")):
            if a.get("target") == "_blank" and "noopener" not in (a.get("rel") or ""):
                err(f'external link {value!r} opens a new tab but lacks rel="noopener"')
            continue
        if value.startswith(("mailto:", "tel:", "data:")) or (tag == "link" and attr == "href" and value.startswith("//")):
            if value.startswith("data:") and tag != "script":
                err(f"inline data: URI found; put the file in src/assets/ and link to it instead")
            continue
        if value == "#":
            placeholders += 1
            continue
        if value.startswith("#"):
            if value[1:] not in scan.ids:
                err(f'{tag} {attr}="{value}" points to an id that doesn\'t exist on this page')
            continue
        if not value.startswith("/") or value.startswith("//"):
            err(f'{tag} {attr}="{value}" is relative; use a root-relative path like "/assets/..." or "/page/"')
            continue

        parts = urlsplit(value)
        path, frag = parts.path, parts.fragment
        if path.endswith(".html"):
            err(f'{tag} {attr}="{value}" links to a .html file; use the clean URL ("/page/")')
            continue
        pages_by_url = {url_for(n): n for n in scans}
        if path in pages_by_url:
            target = pages_by_url[path]
            if frag and frag not in scans[target].ids:
                err(f'{tag} {attr}="{value}": #{frag} doesn\'t exist on {path}')
            continue
        if path in PLANNED:
            continue
        if path.startswith("/assets/"):
            if not exists_exact_case(DIST / path.lstrip("/")):
                err(f'{tag} {attr}="{value}": file not found in src/assets/ (check spelling and capitalization)')
            continue
        if path.rstrip("/") and not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
            err(f'{tag} {attr}="{value}": page URLs need a trailing slash ("{path}/")')
            continue
        err(f'{tag} {attr}="{value}" points to a page that isn\'t built (typo? add it to PAGES or PLANNED)')

    if placeholders:
        notes.append(f'{where}: {placeholders} placeholder link(s) with href="#" (e.g. social icons)')


def check_site_rules(scans, errors):
    """Project-specific content rules."""
    page = scans["contact"]  # the inquiry form lives on /contact/
    netlify_forms = [f for f in page.forms if "data-netlify" in f]
    if not netlify_forms:
        errors.append('/contact/: the inquiry form must keep data-netlify="true" so Netlify Forms detects it')
    for f in netlify_forms:
        if not any(i.get("name") == "form-name" and i.get("value") == f.get("name") for i in page.hidden_inputs):
            errors.append(f'/contact/: Netlify form {f.get("name")!r} needs <input type="hidden" name="form-name" value="{f.get("name")}">')


def check_redirects(errors, site_url):
    """netlify.toml redirects (old WordPress URLs): every target must be a page this
    site builds or a PLANNED one, and no source may be a page that exists (Netlify
    serves an existing file instead of redirecting). Parsed with a regex rather than
    tomllib, which needs Python 3.11+."""
    toml = (SRC.parent / "netlify.toml").read_text(encoding="utf-8")
    built = {url_for(name) for name in ["index", *PAGES]}
    seen = set()
    for block in toml.split("[[redirects]]")[1:]:
        src = re.search(r'^\s*from\s*=\s*"([^"]+)"', block, re.M)
        dst = re.search(r'^\s*to\s*=\s*"([^"]+)"', block, re.M)
        if not (src and dst):
            errors.append(f"netlify.toml: a [[redirects]] block is missing from/to: {block.strip()[:60]!r}")
            continue
        src, dst = src.group(1), dst.group(1)
        if src in seen:
            errors.append(f"netlify.toml: {src} is redirected twice")
        seen.add(src)
        if src.startswith(("http://", "https://")):
            # whole-domain rule for another domain we own: must forward every path to the
            # same path on the primary domain, and be forced so a real page can't answer instead
            if dst != site_url.rstrip("/") + "/:splat" or not src.endswith("/*"):
                errors.append(f"netlify.toml: {src} -> {dst}: a domain rule should be <domain>/* -> {site_url.rstrip('/')}/:splat")
            if not re.search(r'^\s*force\s*=\s*true', block, re.M):
                errors.append(f"netlify.toml: {src}: a domain rule needs force = true")
            continue
        if src.rstrip("/") + "/" in built:
            errors.append(f"netlify.toml: {src} is a page on this site, so Netlify would never redirect it")
        path = urlsplit(dst).path
        if urlsplit(dst).fragment:
            errors.append(f"netlify.toml: {src} -> {dst}: leave out the #fragment, Netlify may not keep it")
        if path not in built and path not in PLANNED:
            errors.append(f"netlify.toml: {src} -> {dst} points to a page that isn't built (add it to PAGES or PLANNED)")


def check_promo_dates(pages, errors, notes):
    """Promotions carry data-ends="YYYY-MM-DD" (last day shown). The page hides them
    after that date; this reminds you to delete the expired ones."""
    today = date.today()
    for name, html in pages.items():
        for value in re.findall(r'data-ends="([^"]*)"', html):
            try:
                ends = date.fromisoformat(value)
            except ValueError:
                errors.append(f'{url_for(name)}: data-ends="{value}" must be a date like 2026-12-31')
                continue
            if ends < today:
                notes.append(f"{url_for(name)}: a promotion ended on {value} and is hidden; remove it from src/pages/{name}.main.html")
    # the announcement bar lives in the shared template (index.html), so check it once
    for value in re.findall(r'data-bar-(?:starts|ends)="([^"]*)"', pages["index"]):
        try:
            ends = date.fromisoformat(value)
        except ValueError:
            errors.append(f'announcement bar: date "{value}" must be like 2026-12-31')
            continue
    for value in re.findall(r'data-bar-ends="([^"]*)"', pages["index"]):
        try:
            ends = date.fromisoformat(value)
        except ValueError:
            continue
        if ends < today:
            notes.append(f"an announcement bar ended on {value} and is hidden; remove it from src/index.html")


def write_sitemap(site_url, names):
    base = site_url.rstrip("/")
    urls = "".join(f"  <url><loc>{base}{url_for(n)}</loc></url>\n" for n in names)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}</urlset>\n",
        encoding="utf-8",
    )


def write_robots(site_url):
    # Allow everything and point crawlers at the sitemap (the 404 page is kept out of search by its
    # noindex tag, which crawlers can only see if robots.txt lets them fetch it).
    (DIST / "robots.txt").write_text(
        "User-agent: *\n"
        "Disallow:\n"
        "\n"
        f"Sitemap: {site_url.rstrip('/')}/sitemap.xml\n",
        encoding="utf-8",
    )


def fill_text(html):
    # longest token first, so a token that's a prefix of another can't clobber it
    for token in sorted(TEXT, key=len, reverse=True):
        html = html.replace(token, TEXT[token])
    return html


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(SRC / "assets", DIST / "assets")
    # browsers and crawlers that skip the <link rel="icon"> tags ask for /favicon.ico at the root
    shutil.copy2(SRC / "assets" / "icons" / "favicon.ico", DIST / "favicon.ico")

    generated = make_pages()
    sources = {"index": SRC / "index.html"}
    sources.update({p.stem: p for p in generated})
    assert set(sources) == {"index", *PAGES}

    pages = {name: fill_text(path.read_text(encoding="utf-8")) for name, path in sources.items()}
    # __SITE_URL__ (e.g. in structured data) = the production domain from the homepage canonical
    site_url = between(pages["index"], '<link rel="canonical" href="', '"', "index.html canonical")
    pages = {name: html.replace("__SITE_URL__", site_url.rstrip("/")) for name, html in pages.items()}
    # __OG_BASE__ (link preview og:url and og:image only) = the address the site is actually served at, so
    # previews work before the domain points here. Netlify sets URL to the site's main address during
    # its builds: the .netlify.app address now, the custom domain once it's added. Locally (no URL),
    # it falls back to the production domain. Canonicals, sitemap and structured data keep __SITE_URL__.
    og_base = os.environ.get("URL", "").rstrip("/")
    if not og_base.startswith("https://"):
        og_base = site_url.rstrip("/")
    pages = {name: html.replace("__OG_BASE__", og_base) for name, html in pages.items()}
    scans = {}
    for name, html in pages.items():
        scans[name] = PageScan()
        scans[name].feed(html)


    errors, notes = [], []
    for token, value in TEXT.items():
        if "TODO" in value:
            notes.append(f"TEXT {token} is still a TODO: {value!r}")
    for name, html in pages.items():
        check_page(name, html, scans, site_url, og_base, errors, notes)
    check_site_rules(scans, errors)
    check_redirects(errors, site_url)
    check_promo_dates(pages, errors, notes)
    for name, html in pages.items():  # location pages waiting on real photos
        n = len(re.findall(r'class="lp-ph[" ]', html))
        if n:
            notes.append(f"{url_for(name)}: {n} \"Photo coming soon\" placeholder(s) still to replace with real photos")

    if errors:
        print("BUILD FAILED:\n  " + "\n  ".join(errors), file=sys.stderr)
        shutil.rmtree(DIST)
        sys.exit(1)

    for name, html in pages.items():
        out = out_path(name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print(f"  {str(out.relative_to(DIST.parent)):<46} {url_for(name):<34} {len(html.encode()) / 1024:6.1f} KB")
    write_sitemap(site_url, [n for n in pages if not PAGES.get(n, {}).get("noindex")])
    print("  dist/sitemap.xml")
    write_robots(site_url)
    print("  dist/robots.txt")
    for note in notes:
        print(f"NOTE: {note}")
    print(f"Link preview images served from {og_base}")
    print(f"Built {len(pages)} pages into {DIST.relative_to(SRC.parent)}/")


if __name__ == "__main__":
    build()
