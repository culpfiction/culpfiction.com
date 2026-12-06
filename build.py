#!/usr/bin/env python3
"""
culpfiction.com site builder. No installs needed, just Python 3.8+.

  python build.py            build the site into ./public
  python build.py --serve    build, then preview at http://localhost:8000

Edit content in content/projects/*.md and settings in content/site.txt,
then run the build again and upload the contents of ./public to your host.
"""
import html
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
OUT = ROOT / "public"
IMG_DIR = STATIC / "images"


# ---------------------------------------------------------------- reading
def read_meta(text):
    """Split 'key: value' header lines from the body at the '---' line."""
    head, _, body = text.partition("\n---")
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
    return meta, body.lstrip("-").strip("\n")


def load_site():
    meta, _ = read_meta((CONTENT / "site.txt").read_text(encoding="utf-8") + "\n---")
    return meta


def load_projects():
    projects = []
    for f in sorted((CONTENT / "projects").glob("*.md")):
        meta, body = read_meta(f.read_text(encoding="utf-8"))
        slug = meta.get("slug") or re.sub(r"^\d+[-_ ]*", "", f.stem)
        tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
        projects.append({
            "slug": slug,
            "title": meta.get("title", slug),
            "tags": tags,
            "thumb": meta.get("thumb", ""),
            "featured": meta.get("featured", "").lower() in ("yes", "true"),
            "hidden": meta.get("hidden", "").lower() in ("yes", "true"),
            "body": body,
        })
    return projects


def tag_slug(tag):
    return re.sub(r"[^A-Za-z0-9]+", "-", tag).strip("-")


# ---------------------------------------------------------------- videos
YT = re.compile(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})")
VM = re.compile(r"vimeo\.com/(?:video/)?(\d+)")


def video_embed(url):
    m = YT.search(url)
    if m:
        src = f"https://www.youtube-nocookie.com/embed/{m.group(1)}?rel=0"
        return f'<div class="video"><iframe src="{src}" title="YouTube video" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
    m = VM.search(url)
    if m:
        src = f"https://player.vimeo.com/video/{m.group(1)}?byline=0&portrait=0&title=0"
        return f'<div class="video"><iframe src="{src}" title="Vimeo video" loading="lazy" allow="fullscreen; picture-in-picture" allowfullscreen></iframe></div>'
    return None


def first_youtube_id(body):
    m = YT.search(body)
    return m.group(1) if m else None


# ---------------------------------------------------------------- images
def localize(url, name):
    """Download a remote image into static/images once; return the site path.
    If the download fails, keep using the remote URL (and say so)."""
    if not url or not url.startswith(("http://", "https://")):
        return url
    ext = os.path.splitext(url.split("?")[0])[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        ext = ".jpg"
    dest = IMG_DIR / f"{name}{ext}"
    if not dest.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
            IMG_DIR.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            print(f"  saved  {dest.relative_to(ROOT)}")
        except Exception as e:  # noqa: BLE001
            print(f"  ! could not download {url} ({e}); using the remote link")
            return url
    return "/images/" + dest.name


# ---------------------------------------------------------------- text
def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", t)
    links = []

    def keep(m):
        links.append(f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>')
        return f"\x00{len(links) - 1}\x00"

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", keep, t)
    t = re.sub(r"(?<![\"=])(https?://[^\s<]+[^\s<.,;:)])",
               r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return re.sub(r"\x00(\d+)\x00", lambda m: links[int(m.group(1))], t)


def render_body(body, slug):
    out = []
    img_n = 0
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block:
            continue
        lines = block.splitlines()
        if len(lines) == 1 and re.fullmatch(r"https?://\S+", block) and video_embed(block):
            out.append(video_embed(block))
        elif block.startswith("## "):
            out.append(f"<h2>{inline(block[3:])}</h2>")
        elif block.startswith("# "):
            out.append(f"<h2>{inline(block[2:])}</h2>")
        elif m := re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", block):
            img_n += 1
            src = localize(m.group(2), f"{slug}-{img_n}")
            out.append(f'<p class="img"><img src="{src}" alt="{html.escape(m.group(1))}" loading="lazy"></p>')
        else:
            out.append("<p>" + "<br>\n".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- pages
def page(site, title, content, desc=""):
    name = site.get("title", "culpfiction")
    full = name if title == name else f"{title} | {name}"
    logo = site.get("logo_path")
    brand = (f'<img src="{logo}" alt="{html.escape(name)}" width="299" height="128">'
             if logo else f'<span class="wordmark">{html.escape(name)}</span>')
    email = site.get("email", "")
    contact = f' &middot; <a href="mailto:{email}">{email}</a>' if email else ""
    desc = desc or site.get("description", "")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header class="site-header"><a href="/" class="brand">{brand}</a></header>
<main>
{content}
</main>
<footer class="site-footer">&copy; {html.escape(site.get("owner", name))}{contact}</footer>
</body>
</html>
"""


def grid(projects, current=None):
    cards = []
    for p in projects:
        tags = ", ".join(f'<a href="/filter/{tag_slug(t)}/">{html.escape(t)}</a>' for t in p["tags"])
        cls = ' class="current"' if p["slug"] == current else ""
        cards.append(f"""<li{cls}>
  <a href="/{p['slug']}/" class="thumb"><img src="{p['thumb_src']}" alt="" width="320" height="210" loading="lazy"></a>
  <a href="/{p['slug']}/" class="title">{html.escape(p['title'])}</a>
  <div class="tags">{tags or "&nbsp;"}</div>
</li>""")
    return '<ul class="grid">\n' + "\n".join(cards) + "\n</ul>"


def project_block(p):
    return f"""<article class="project">
<h1>{html.escape(p['title'])}</h1>
{p['html']}
</article>"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build():
    site = load_site()
    everything = load_projects()
    projects = [p for p in everything if not p["hidden"]]
    print(f"Building {len(projects)} projects ({len(everything) - len(projects)} hidden)")

    if site.get("logo"):
        site["logo_path"] = localize(site["logo"], "header")

    # Hidden projects get their images saved too, so they're kept even
    # after the old host goes away; they just aren't published.
    for p in everything:
        thumb = p["thumb"]
        if not thumb:
            vid = first_youtube_id(p["body"])
            thumb = f"https://img.youtube.com/vi/{vid}/mqdefault.jpg" if vid else ""
        p["thumb_src"] = localize(thumb, f"thumb-{p['slug']}") or "/images/placeholder.svg"
        p["html"] = render_body(p["body"], p["slug"])

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)

    featured = next((p for p in projects if p["featured"]), projects[0] if projects else None)
    home = (project_block(featured) if featured else "") + "\n" + grid(projects)
    write(OUT / "index.html", page(site, site.get("title", "culpfiction"), home))

    for p in projects:
        desc = re.sub(r"<[^>]+>", " ", p["html"])
        desc = " ".join(desc.split())[:160]
        write(OUT / p["slug"] / "index.html",
              page(site, p["title"], project_block(p) + "\n" + grid(projects, p["slug"]), desc))

    tags = {}
    for p in projects:
        for t in p["tags"]:
            tags.setdefault(t, []).append(p)
    for t, ps in tags.items():
        body = f'<h1 class="filter-title">{html.escape(t)} <a href="/">&times; show all</a></h1>\n' + grid(ps)
        write(OUT / "filter" / tag_slug(t) / "index.html", page(site, t, body))

    write(OUT / "404.html", page(site, "Not found",
          '<article class="project"><h1>Page not found</h1><p><a href="/">Back to the homepage</a></p></article>\n' + grid(projects)))
    print(f"Done. {len(projects)} project pages, {len(tags)} tag pages -> {OUT.relative_to(ROOT)}/")


def serve():
    import functools
    import http.server
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print("Preview at http://localhost:8000  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        serve()
