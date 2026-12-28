"""Turns posts/*.md into a finished website in _site/.

    python build.py            build it
    python build.py --serve    build it and look at it on http://localhost:8000

How it works, top to bottom:
  1. read_post   splits a file into its settings (title, date...) and its text
  2. to_html     turns the text into HTML and moves footnotes into the margin
  3. build       wraps every post in the page layout, writes the home page,
                 and copies the frog, fonts and images across
"""
import html
import math
import re
import shutil
import sys
import tomllib
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))

# Each design, and the variants it comes in. The first variant is the default.
DESIGNS = {
    "almanac": ("",),
    "moon": ("rest", "midnight", "jelly", "summit"),
}
DESIGN = SITE.get("design", "almanac")
if DESIGN not in DESIGNS:
    sys.exit(f"site.toml: design must be one of {', '.join(DESIGNS)}")
VARIANT = SITE.get("variant") if SITE.get("variant") in DESIGNS[DESIGN] else DESIGNS[DESIGN][0]

LAYOUT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{tab}</title>
<meta name="description" content="{description}">
<link rel="icon" href="static/icon.png">
<link rel="stylesheet" href="static/{design}.css">
</head>
<body class="{kind}">
{scene}
<div class="page">
{body}
</div>
<script src="static/frog.js"></script>
</body>
</html>
"""


def read_post(path):
    """A post starts with settings between two --- lines, then the essay."""
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = re.match(r"---\n(.*?)\n---[ \t]*(?:\n|$)(.*)", text, re.S)
    if not match:
        sys.exit(f"{path.name}: must start with a --- block holding title and date")
    settings = {}
    for line in match[1].splitlines():
        key, colon, value = line.partition(":")
        if colon:
            settings[key.strip().lower()] = value.strip().strip("\"'")
    if settings.get("draft", "").lower() in ("true", "yes"):
        return None
    if not settings.get("title"):
        sys.exit(f"{path.name}: no title")
    try:
        day = date.fromisoformat(settings.get("date", ""))
    except ValueError:
        sys.exit(f"{path.name}: date must look like 2026-12-27")
    # The web address comes from the file name: "My Essay.md" -> my-essay.html
    slug = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")
    if slug in ("", "index"):
        sys.exit(f"{path.name}: pick a different file name")
    return {
        "title": html.escape(settings["title"]),
        "subtitle": html.escape(settings.get("subtitle", "")),
        "date": day,
        "slug": slug,
        "text": match[2],
    }


def to_html(text):
    """Returns the essay as HTML, plus its table of contents."""
    md = markdown.Markdown(
        extensions=["footnotes", "toc", "smarty", "tables", "fenced_code", "sane_lists", "nl2br"],
        extension_configs={"toc": {"toc_depth": "2-3"}},
    )
    page = md.convert(text)

    # Markdown puts footnotes in a list at the bottom. Collect them...
    notes = {}
    bottom = re.search(r'<div class="footnote">.*</div>\s*$', page, re.S)
    if bottom:
        page = page[: bottom.start()]
        for name, note in re.findall(r'<li id="fn:(.*?)">(.*?)</li>\s*(?=<li id="fn:|</ol>)', bottom[0], re.S):
            note = re.sub(r'(&#160;)?<a class="footnote-backref".*?</a>', "", note)
            note = re.sub(r"</p>\s*<p>", "<br><br>", note)
            notes[name] = re.sub(r"</?p>", "", note).strip()

    # ...and place each one right where it is mentioned, so CSS can float it.
    def place(match):
        name, number, punctuation = match.groups()
        mark = f'<span class="ref">{number}</span>'
        note = notes.pop(name, None)  # only the first mention carries the note
        return mark + punctuation + (f'<span class="note">{mark}{note}</span>' if note else "")

    page = re.sub(
        r'<sup id="fnref\d*:.*?"><a class="footnote-ref" href="#fn:(.*?)">(.*?)</a></sup>([.,;:!?]*)', place, page
    )
    contents = md.toc if len(md.toc_tokens) > 1 else ""
    return page, contents


def nice_date(day):
    return f'<time datetime="{day}">{day:%Y.%m.%d}</time>'


# ---- almanac design ----

PHASES = ("New moon", "Waxing crescent", "First quarter", "Waxing gibbous",
          "Full moon", "Waning gibbous", "Last quarter", "Waning crescent")
FROG = """<div class="frog" data-above aria-hidden="true"><img src="static/frogs/almanac-body.webp" alt="">
<img class="head" src="static/frogs/almanac-head.webp" alt=""></div>"""
SEAL = '<img class="seal" src="static/seal.svg" alt="">'


def moon_shape(month):
    """Draws the moon. month runs from 0 (new) through 0.5 (full) to 1 (new again)."""
    # The shadow is half the circle, plus or minus an ellipse. Waning is the mirror image.
    part = month if month <= 0.5 else 1 - month
    bulge = math.cos(part * 2 * math.pi) * 9
    shadow = f"M0 -9A9 9 0 0 0 0 9A{abs(bulge):.2f} 9 0 0 {0 if bulge > 0 else 1} 0 -9Z"
    flip = "" if month <= 0.5 else ' transform="scale(-1 1)"'
    return f'<circle r="9"/><path d="{shadow}"{flip}/>'


def moon_phase(day):
    """The moon on that day: its name, and a small drawing of it."""
    # Days since a known new moon, wrapped to one lunar month of 29.53 days
    month = ((day - date(2000, 1, 6)).days - 0.26) / 29.530588 % 1
    name = PHASES[round(month * 8) % 8]
    return name, (f'<svg class="phase" viewBox="-10 -10 20 20" role="img" aria-label="{name}">'
                  f'<title>{name}</title>{moon_shape(month)}</svg>')


def moon_arc():
    """The whole lunar month in an arch over the frog. frog.js marks tonight's moon."""
    moons = []
    for i in range(9):
        angle = math.radians(180 + i * 22.5)
        x, y, size = 200 * math.cos(angle), 200 * math.sin(angle), 1.15 + 0.55 * math.sin(math.pi * i / 8)
        moons.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({size:.2f})">{moon_shape(i / 8)}</g>')
    return f'<svg class="arc" viewBox="-225 -222 450 240" aria-hidden="true">{"".join(moons)}</svg>'


def long_date(day):
    return f'<time datetime="{day}">{day:%B} {day.day}, {day.year}</time>'


def about():
    """The text in about.md, then an icon for each account named in site.toml."""
    file = ROOT / "about.md"
    text = to_html(file.read_text(encoding="utf-8-sig"))[0] if file.exists() else ""
    links = ""
    for key, label, site in (
        ("twitter", "Twitter", "https://x.com/"),
        ("instagram", "Instagram", "https://www.instagram.com/"),
        ("linkedin", "LinkedIn", "https://www.linkedin.com/in/"),
    ):
        account = html.escape(SITE.get(key, "").strip().lstrip("@"))
        if account:
            icon = (ROOT / f"static/icons/{key}.svg").read_text(encoding="utf-8").strip()
            links += f'<a href="{site}{account}" aria-label="{label}" title="{label}">{icon}</a>\n'
    return text + (f'\n<p class="links">{links}</p>' if links else "")


def credit():
    """The line at the bottom of every page saying how the site was made."""
    text = html.escape(SITE.get("credit", "").strip())
    return f'<p class="credit">{text}</p>' if text else ""


def almanac_rows(posts):
    """One row per essay: its moon, its title, its date. Used on the home page and after an essay."""
    rows = "\n".join(
        f'<li><a href="{p["slug"]}.html">{moon_phase(p["date"])[1]}<div><b>{p["title"]}</b>'
        + (f'<span>{p["subtitle"]}</span>' if p["subtitle"] else "")
        + f'</div>{long_date(p["date"])}</a></li>'
        for p in posts
    )
    return f'<ul class="list">\n{rows}\n</ul>'


def almanac_home(posts, name, line):
    return f"""<div class="sign">{moon_arc()}{FROG}</div>
<h1>{name}</h1>
<section class="about" aria-label="About">
{about()}</section>
<main aria-label="{line}">
{almanac_rows(posts)}
</main>
<footer>{credit()}</footer>"""


def citation(post, name):
    """How to cite the essay, as plain text and as BibTeX."""
    day = post["date"]
    first, _, last = name.rpartition(" ")
    author = f"{last}, {first}" if first else name
    address = SITE.get("address", "").strip().rstrip("/")
    link = html.escape(f'{address}/{post["slug"]}.html') if address else ""
    plain = f'{author}. "{post["title"]}." {day:%B} {day.day}, {day.year}.' + (f"\n{link}" if link else "")
    key = re.sub(r"[^a-z0-9]", "", last.lower()) + f"{day.year}" + post["slug"].split("-")[0]
    lines = [f"  author = {{{author}}}", f'  title  = {{{post["title"]}}}', f"  year   = {{{day.year}}}", f"  month  = {{{day:%b}}}"]
    if link:
        lines.append(f"  url    = {{{link}}}")
    bibtex = f"@misc{{{key},\n" + ",\n".join(lines) + "\n}"
    return f"""<details class="cite"><summary>Cite this essay</summary>
<pre>{plain}</pre>
<pre>{bibtex}</pre>
</details>"""


def almanac_essay(post, essay, contents, name, email, others):
    drawing = moon_phase(post["date"])[1]
    subtitle = f'<p class="sub">{post["subtitle"]}</p>' if post["subtitle"] else ""
    minutes = max(1, round(len(post["text"].split()) / 230))
    side = f'<nav class="contents" aria-label="Contents"><div><p>Contents</p>{contents}</div></nav>' if contents else ""
    # The seal goes right after the last word, when the essay ends in a paragraph
    essay = essay.rstrip()
    essay = essay[:-4] + f" {SEAL}</p>" if essay.endswith("</p>") else f"{essay}\n<p>{SEAL}</p>"
    more = f'<section class="more"><h2>More essays</h2>\n{almanac_rows(others[:3])}</section>' if others else ""
    reply = f'<p>Reply by email: <a href="mailto:{email}">{email}</a></p>' if email else ""
    return f"""<div class="top"><a href="index.html">{name}</a></div>
<header>{drawing}
<p class="when">{long_date(post["date"])}</p>
<h1>{post["title"]}</h1>
{subtitle}
<p class="length">{minutes} minute read</p></header>
{side}
<main>
{essay}
</main>
<div class="end">
{more}
{citation(post, name)}
</div>
<footer>{FROG}
{reply}<p><a href="index.html">All essays</a></p>
<p>&copy; {post["date"].year} {name}</p>
{credit()}</footer>"""


# ---- moon design ----

def scene():
    """The picture at the top of the page, from scenes/moon.html, with its blanks filled in."""
    page = (ROOT / "scenes/moon.html").read_text(encoding="utf-8")

    def picture(kind, fallback=""):
        file = f"static/frogs/{VARIANT}-{kind}.webp"
        return file if (ROOT / file).exists() else fallback

    land = picture("land")
    blanks = {
        "variant": VARIANT,
        "land": f'<img class="land" src="{land}" alt="">' if land else "",
        "perch": picture("perch", "static/frogs/rest-perch.webp"),
    }
    for blank, value in blanks.items():
        page = page.replace("{" + blank + "}", value)
    return page


def moon_home(posts, name, line):
    items = "\n".join(
        f'<li><a href="{p["slug"]}.html"><span><b>{p["title"]}</b><i></i></span>{nice_date(p["date"])}</a></li>'
        for p in posts
    )
    return f"""<main>
<h1>{name}</h1>
<p class="sub">{line}</p>
<ul class="list">
{items}
</ul>
</main>"""


def moon_essay(post, essay, contents, name, email):
    subtitle = f'<p class="sub">{post["subtitle"]}</p>' if post["subtitle"] else ""
    reply = f'<footer>Reply by email: <a href="mailto:{email}">{email}</a></footer>' if email else ""
    side = f'<nav class="contents" aria-label="Contents"><div>{contents}</div></nav>' if contents else ""
    return f"""<div class="top"><a href="index.html">{name}</a></div>
{side}
<main>
<header>{nice_date(post["date"])}
<h1>{post["title"]}</h1>
{subtitle}</header>
{essay}
</main>
{reply}"""


def build():
    posts = [p for p in map(read_post, sorted((ROOT / "posts").glob("*.md"))) if p]
    posts.sort(key=lambda p: p["date"], reverse=True)
    slugs = [p["slug"] for p in posts]
    if len(slugs) != len(set(slugs)):
        sys.exit("Two posts have the same file name once spaces and symbols are removed")

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT / "static")
    if (ROOT / "posts/images").exists():
        shutil.copytree(ROOT / "posts/images", OUT / "images")

    name = html.escape(SITE["name"])
    line = html.escape(SITE["line"])
    email = html.escape(SITE.get("email", ""))

    top = scene() if DESIGN == "moon" else ""
    for post in posts:
        essay, contents = to_html(post["text"])
        if DESIGN == "almanac":
            body = almanac_essay(post, essay, contents, name, email, [p for p in posts if p is not post])
        else:
            body = moon_essay(post, essay, contents, name, email)
        page = LAYOUT.format(design=DESIGN, scene=top, tab=f'{post["title"]} | {name}',
                             description=post["subtitle"] or post["title"], kind=f"essay {VARIANT}".strip(), body=body)
        (OUT / f'{post["slug"]}.html').write_text(page, encoding="utf-8")

    body = almanac_home(posts, name, line) if DESIGN == "almanac" else moon_home(posts, name, line)
    page = LAYOUT.format(design=DESIGN, scene=top, tab=name, description=f"{name}. {line}",
                         kind=f"home {VARIANT}".strip(), body=body)
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"Built {len(posts)} post(s) into {OUT.name}/")


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        from functools import partial
        from http.server import HTTPServer, SimpleHTTPRequestHandler

        print("Open http://localhost:8000  (Ctrl+C to stop)")
        try:
            HTTPServer(("127.0.0.1", 8000), partial(SimpleHTTPRequestHandler, directory=OUT)).serve_forever()
        except KeyboardInterrupt:
            pass
