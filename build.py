#!/usr/bin/env python3
"""Builds every page of mochijapan.app as plain static HTML. Python 3 only, nothing to install.

    python3 build.py               write all pages (run after every change in src/)
    python3 build.py --check       exit 1 if the pages are not up to date with src/
    python3 build.py --press-kit   also put src/press-kit/*.txt into press/mochi-press-kit.zip
    python3 build.py --og          also redraw the share images (needs Google Chrome)

English lives at the root (/privacy/), the other languages under /de/, /es/, /fr/ and /it/.
The generated files are committed: GitHub Pages serves the repository as it is.
"""
import html
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
SITE = "https://mochijapan.app/"
APP_ID = "6843756155"
STORE_URL = f"https://apps.apple.com/app/id{APP_ID}"
PRESS_KIT = ROOT / "press/mochi-press-kit.zip"

# code: (own name, Open Graph locale, width of Apple's badge at 1px height)
LANGUAGES = {
    "en": ("English", "en_US", 119.66407 / 40),
    "de": ("Deutsch", "de_DE", 119.66407 / 40),
    "es": ("Español", "es_ES", 119.66407 / 40),
    "fr": ("Français", "fr_FR", 126.50751 / 40),
    "it": ("Italiano", "it_IT", 119.66407 / 40),
}
PAGES = ["landing", "support", "privacy", "terms", "press"]
BADGE_HEIGHT = 52
OG_VERSION = "2"  # bump when the share images change: social networks cache them by URL

GLOBE = ('<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">'
         '<g fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/>'
         '<path d="M3 12h18M12 3c5.4 5.2 5.4 12.8 0 18M12 3c-5.4 5.2-5.4 12.8 0 18"/></g></svg>')


def page_path(lang, page):
    """Path below the site root: "", "privacy/", "de/", "de/privacy/"."""
    return ("" if lang == "en" else lang + "/") + ("" if page == "landing" else page + "/")


def fill(template, values, where):
    """Replaces {{key}}; an unknown key is an error."""
    def value(match):
        if match.group(1) not in values:
            sys.exit(f"{where}: no value for {{{{{match.group(1)}}}}}")
        return values[match.group(1)]
    return re.sub(r"\{\{(\w+)\}\}", value, template)


def french_spaces(text):
    """French puts a no-break space inside « » and before : ; ? ! (and in 1 000)."""
    text = re.sub(r" ([:;?!»])", " \\1", text)
    return re.sub(r"(?<=\d) (?=\d{3}\b)", " ", text.replace("« ", "« "))


def load(lang):
    folder = SRC / "content" / lang
    tidy = french_spaces if lang == "fr" else lambda text: text
    strings = json.loads(tidy((folder / "strings.json").read_text("utf-8")))
    for page in ("support", "privacy", "terms"):
        strings[page] = tidy((folder / f"{page}.html").read_text("utf-8"))
    return strings


def attribute(text):
    return html.escape(html.unescape(text), quote=True).replace("&#x27;", "'")


def head(lang, page, strings, root):
    meta = strings["meta"][page]
    url = SITE + page_path(lang, page)
    title, description = attribute(meta["title"]), attribute(meta["description"])
    og_title = attribute(meta.get("og_title", meta["title"]))
    og_description = attribute(meta.get("og_description", meta["description"]))
    image = f"{SITE}assets/og{'' if lang == 'en' else '-' + lang}.png?v={OG_VERSION}"
    image_alt = attribute(strings["meta"]["og_image_alt"])
    lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{title}</title>",
        f'<meta name="description" content="{description}">',
        f'<link rel="canonical" href="{url}">',
        *(f'<link rel="alternate" hreflang="{code}" href="{SITE}{page_path(code, page)}">' for code in LANGUAGES),
        f'<link rel="alternate" hreflang="x-default" href="{SITE}{page_path("en", page)}">',
        f'<meta name="apple-itunes-app" content="app-id={APP_ID}">',
        f'<meta name="theme-color" content="{"#FAF6F0" if page == "landing" else "#FFFFFF"}">',
        '<meta name="color-scheme" content="light">',
        "",
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Mochi">',
        f'<meta property="og:locale" content="{LANGUAGES[lang][1]}">',
        *(f'<meta property="og:locale:alternate" content="{LANGUAGES[code][1]}">' for code in LANGUAGES if code != lang),
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:title" content="{og_title}">',
        f'<meta property="og:description" content="{og_description}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{image_alt}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{og_title}">',
        f'<meta name="twitter:description" content="{og_description}">',
        f'<meta name="twitter:image" content="{image}">',
        f'<meta name="twitter:image:alt" content="{image_alt}">',
        "",
        f'<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">',
        f'<link rel="icon" href="{root}favicon-32.png" type="image/png" sizes="32x32">',
        f'<link rel="apple-touch-icon" href="{root}apple-touch-icon.png">',
    ]
    if page == "landing":
        lines.append(f'<link rel="preload" href="{root}assets/fonts/mplus-rounded-1c-extrabold.woff2" '
                     'as="font" type="font/woff2" crossorigin>')
    lines += [
        f'<link rel="stylesheet" href="{root}{"home" if page == "landing" else "style"}.css">',
        f'<link rel="stylesheet" href="{root}site.css">',
        f'<script src="{root}site.js" defer></script>',
    ]
    return "\n".join(lines)


def switcher(lang, page, strings, root):
    """The language menu. <details>, so it also works without JavaScript; site.js adds Escape and click-outside."""
    items = []
    for code, (name, _, _) in LANGUAGES.items():
        href = (root + page_path(code, page)) or "./"
        current = ' aria-current="true"' if code == lang else ""
        items.append(f'<li><a href="{href}" hreflang="{code}" lang="{code}" data-lang="{code}"{current}>{name}</a></li>')
    return (f'<details class="lang" data-page-lang="{lang}">'
            f'<summary><span class="visually-hidden">{strings["common"]["language"]}: </span>{GLOBE}'
            f'<span>{lang.upper()}</span><span class="visually-hidden">, {LANGUAGES[lang][0]}</span></summary>'
            f'<ul class="lang-menu">{"".join(items)}</ul></details>')


def badge(lang, strings, root):
    width = round(BADGE_HEIGHT * LANGUAGES[lang][2], 2)
    return (f'<p class="store"><a class="store-badge" href="{STORE_URL}">'
            f'<img src="{root}assets/badges/app-store-{lang}.svg" alt="{attribute(strings["common"]["badge_alt"])}" '
            f'width="{width:g}" height="{BADGE_HEIGHT}"></a></p>')


def render(lang, page, strings):
    root = "../" * page_path(lang, page).count("/")
    common = dict(strings["common"])
    megabytes = f"{PRESS_KIT.stat().st_size / 2**20:.1f}".replace(".", common["decimal"])
    common.update(
        root=root,
        store_url=STORE_URL,
        press_subject=quote(common["press_subject"]),
        zip_size=common["zip_size"].replace("{mb}", megabytes),
        switcher=switcher(lang, page, strings, root),
        badge=badge(lang, strings, root),
    )
    where = f"{lang}/{page}"
    if page == "landing":
        body = fill((SRC / "pages/landing.html").read_text("utf-8"),
                    {**common, **strings["landing"], "press_size": common["zip_size"]}, where)
    else:
        if page == "press":
            content = fill((SRC / "pages/press.html").read_text("utf-8"), {**common, **strings["press"]}, where)
            common["credit"] = f'\n  <p class="credit">{common["apple_credit"]}</p>'
        else:
            content = strings[page]
            common["credit"] = ""
        common["notice"] = ""
        if lang != "en" and page in ("privacy", "terms"):
            english = root + page_path("en", page)
            common["notice"] = f'<p class="translation-notice">{fill(common["translation_notice"], {"english": english}, where)}</p>\n'
        for name in ("support", "privacy", "terms"):
            common["current_" + name] = ' aria-current="page"' if name == page else ""
        common["content"] = content.strip()
        body = fill((SRC / "pages/document.html").read_text("utf-8"), common, where)
    return (f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n{head(lang, page, strings, root)}\n</head>\n'
            f"<body>\n{body.strip()}\n</body>\n</html>\n")


def check_keys(all_strings):
    for lang, strings in all_strings.items():
        for section in ("meta", "common", "landing", "press"):
            extra = {"translation_notice"} if section == "common" and lang != "en" else set()
            difference = (set(strings[section]) ^ set(all_strings["en"][section])) - extra
            if difference:
                sys.exit(f"{lang}/{section}: keys differ from English: {sorted(difference)}")


def update_press_kit():
    """Replaces the text files in the ZIP and keeps the images as they are."""
    folder = "mochi-press-kit/"
    with zipfile.ZipFile(PRESS_KIT) as old:
        entries = [(info, old.read(info)) for info in old.infolist() if not info.filename.endswith(".txt")]
    with zipfile.ZipFile(PRESS_KIT, "w", zipfile.ZIP_DEFLATED) as new:
        for info, data in entries:
            new.writestr(info, data)
        for path in sorted((SRC / "press-kit").glob("*.txt")):
            new.write(path, folder + path.name)


def draw_share_images(all_strings):
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    template = (SRC / "og.html").read_text("utf-8")
    for lang, strings in all_strings.items():
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "og.html"
            page.write_text(fill(template, {
                "lang": lang, "base": ROOT.as_uri() + "/", "title": strings["landing"]["hero_title"],
                "text": strings["common"]["og_text"],
            }, "og"), "utf-8")
            out = ROOT / f"assets/og{'' if lang == 'en' else '-' + lang}.png"
            subprocess.run([chrome, "--headless=new", f"--user-data-dir={folder}/profile", "--hide-scrollbars",
                            "--window-size=1200,630", "--allow-file-access-from-files", "--virtual-time-budget=3000",
                            f"--screenshot={out}", page.as_uri()], check=True, capture_output=True, timeout=60)
            print("drew", out.relative_to(ROOT))


def main():
    arguments = set(sys.argv[1:])
    if arguments - {"--check", "--press-kit", "--og"}:
        sys.exit(__doc__)
    all_strings = {lang: load(lang) for lang in LANGUAGES}
    check_keys(all_strings)
    if "--press-kit" in arguments:
        update_press_kit()
    if "--og" in arguments:
        draw_share_images(all_strings)
    stale = []
    for lang, strings in all_strings.items():
        for page in PAGES:
            path = ROOT / page_path(lang, page) / "index.html"
            text = render(lang, page, strings)
            if path.exists() and path.read_text("utf-8") == text:
                continue
            stale.append(str(path.relative_to(ROOT)))
            if "--check" not in arguments:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, "utf-8")
    print("\n".join(stale) or "All pages are up to date.")
    if stale and "--check" in arguments:
        sys.exit(1)


if __name__ == "__main__":
    main()
