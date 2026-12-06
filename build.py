#!/usr/bin/env python3
"""
culpfiction.com site builder. No installs needed, just Python 3.8+.

  python build.py            build the site into ./public
  python build.py --serve    build, then preview at http://localhost:8000

Edit content in content/projects/*.md, content/about.md and content/site.txt,
then run the build again. Pushing to GitHub rebuilds and publishes the site.
"""
import html
import json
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
FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
         "&family=Space+Grotesk:wght@500;600;700&display=swap")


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


def split_list(value, sep=","):
    return [v.strip() for v in (value or "").split(sep) if v.strip()]


def load_site():
    meta, _ = read_meta((CONTENT / "site.txt").read_text(encoding="utf-8") + "\n---")
    return meta


def load_projects():
    projects = []
    for f in sorted((CONTENT / "projects").glob("*.md")):
        meta, body = read_meta(f.read_text(encoding="utf-8"))
        slug = meta.get("slug") or re.sub(r"^\d+[-_ ]*", "", f.stem)
        projects.append({
            "slug": slug,
            "title": meta.get("title", slug),
            "tags": split_list(meta.get("tags")),
            "thumb": meta.get("thumb", ""),
            "card": meta.get("card", ""),
            "preview": meta.get("preview", ""),
            "role": meta.get("role", ""),
            "client": meta.get("client", ""),
            "year": meta.get("year", ""),
            "featured": meta.get("featured", "").lower() in ("yes", "true"),
            "hidden": meta.get("hidden", "").lower() in ("yes", "true"),
            "body": body,
        })
    return projects


def slugify(text):
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")


tag_slug = slugify


def esc(text):
    return html.escape(text or "")


def obfuscate(text):
    """Write an email address as HTML character codes to slow down spam bots."""
    return "".join(f"&#{ord(c)};" for c in text)


# ---------------------------------------------------------------- images
def fetch(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    print(f"  saved  {dest.relative_to(ROOT)}")


def localize(url, name, fallbacks=()):
    """Download a remote image into static/images once; return the site path.
    Tries each URL in turn. If every download fails, keep using the last
    remote URL (and say so)."""
    urls = [u for u in (url, *fallbacks) if u]
    if not urls:
        return ""
    if not urls[0].startswith(("http://", "https://")):
        return "/" + urls[0].lstrip("/")
    for i, u in enumerate(urls):
        ext = os.path.splitext(u.split("?")[0])[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
            ext = ".jpg"
        dest = IMG_DIR / f"{name}{ext}"
        if dest.exists():
            return "/images/" + dest.relative_to(IMG_DIR).as_posix()
        try:
            fetch(u, dest)
            return "/images/" + dest.relative_to(IMG_DIR).as_posix()
        except Exception as e:  # noqa: BLE001
            if i == len(urls) - 1:
                print(f"  ! could not download {u} ({e}); using the remote link")
    return urls[-1]


# ---------------------------------------------------------------- videos
YT = re.compile(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})")
VM = re.compile(r"vimeo\.com/(?:video/)?(\d+)")
_vimeo_cache = {}


def vimeo_thumb(vid):
    """Ask Vimeo for a video's still image (no account needed)."""
    if vid not in _vimeo_cache:
        try:
            req = urllib.request.Request(f"https://vimeo.com/api/v2/video/{vid}.json",
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                _vimeo_cache[vid] = json.load(r)[0].get("thumbnail_large", "")
        except Exception:  # noqa: BLE001
            _vimeo_cache[vid] = ""
    return _vimeo_cache[vid]


def yt_still(vid):
    return f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"


def video_info(url):
    """(embed src, still image) for a YouTube or Vimeo link, or None."""
    m = YT.search(url)
    if m:
        return (f"https://www.youtube-nocookie.com/embed/{m.group(1)}?rel=0&autoplay=1",
                yt_still(m.group(1)))
    m = VM.search(url)
    if m:
        return (f"https://player.vimeo.com/video/{m.group(1)}?byline=0&portrait=0&title=0&autoplay=1",
                vimeo_thumb(m.group(1)))
    return None


def video_embed(url, label="video"):
    """A still image with a play button. The real player only loads on click,
    which keeps pages fast."""
    info = video_info(url)
    if not info:
        return None
    src, still = info
    img = f'<img src="{esc(still)}" alt="" loading="lazy">' if still else ""
    noscript_src = src.replace("&autoplay=1", "")
    return (f'<div class="video" data-src="{esc(src)}">'
            f'<button type="button" class="video-play" aria-label="Play {esc(label)}">{img}'
            f'<span class="play-icon" aria-hidden="true"></span></button>'
            f'<noscript><iframe src="{esc(noscript_src)}" title="{esc(label)}" allowfullscreen></iframe></noscript>'
            f'</div>')


def first_video(body):
    for line in body.splitlines():
        line = line.strip()
        if YT.search(line) or VM.search(line):
            return line
    return None


# ---------------------------------------------------------------- text
def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", t)
    links = []

    def keep(m):
        href = m.group(2)
        ext = href.startswith(("http://", "https://"))
        attrs = ' target="_blank" rel="noopener"' if ext else ""
        links.append(f'<a href="{href}"{attrs}>{m.group(1)}</a>')
        return f"\x00{len(links) - 1}\x00"

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", keep, t)
    t = re.sub(r"(?<![\"=])(https?://[^\s<]+[^\s<.,;:)])",
               r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return re.sub(r"\x00(\d+)\x00", lambda m: links[int(m.group(1))], t)


def render_body(body, slug, title="video"):
    out = []
    img_n = 0
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if not block:
            continue
        lines = block.splitlines()
        if len(lines) == 1 and re.fullmatch(r"https?://\S+", block) and video_embed(block):
            out.append(video_embed(block, title))
        elif block.startswith("## "):
            out.append(f"<h2>{inline(block[3:])}</h2>")
        elif block.startswith("# "):
            out.append(f"<h2>{inline(block[2:])}</h2>")
        elif m := re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", block):
            img_n += 1
            src = localize(m.group(2), f"{slug}-{img_n}")
            out.append(f'<p class="img"><img src="{src}" alt="{esc(m.group(1))}" loading="lazy"></p>')
        else:
            out.append("<p>" + "<br>\n".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- shared pieces
PLAY_SVG = '<svg width="14" height="16" viewBox="0 0 14 16" aria-hidden="true"><path d="M1 1.5v13l12-6.5z" fill="currentColor"/></svg>'


def contact_href(site):
    email = site.get("email", "")
    return "mailto:" + obfuscate(email) if email else "/about/"


def site_header(site, current=""):
    logo = site.get("logo_path")
    name = site.get("title", "culpfiction")
    brand = (f'<img src="{logo}" alt="{esc(name)}" width="285" height="128">'
             if logo else f'<span class="wordmark">{esc(name)}</span>')
    nav = []
    for label, href, key in (("Work", "/#work", "work"), ("Contact", "/contact/", "contact")):
        cur = ' aria-current="page"' if key == current else ""
        nav.append(f'<a href="{href}"{cur}>{label}</a>')
    return (f'<header class="site-header"><div class="wrap">'
            f'<a href="/" class="brand">{brand}</a>'
            f'<nav class="site-nav" aria-label="Main">{"".join(nav)}</nav>'
            f'</div></header>')


def social_links(site):
    out = []
    for pair in split_list(site.get("links"), ";"):
        if "=" in pair:
            label, url = pair.split("=", 1)
            out.append(f'<a href="{esc(url.strip())}" target="_blank" rel="noopener">{esc(label.strip())}</a>')
    return out


def site_footer(site):
    email = site.get("email", "")
    cta = ""
    if email:
        cta = (f'<div><p class="eyebrow muted">Have a project in mind?</p>'
               f'<a class="footer-email" href="mailto:{obfuscate(email)}">{obfuscate(email)}</a></div>')
    links = social_links(site)
    nav = f'<nav class="footer-links" aria-label="Elsewhere">{"".join(links)}</nav>' if links else ""
    return (f'<footer class="site-footer" id="contact"><div class="wrap footer-top">{cta}{nav}</div>'
            f'<div class="wrap footer-bottom">&copy; {esc(site.get("owner", ""))} &middot; {esc(site.get("title", ""))}</div>'
            f'</footer>')


def page(site, title, content, desc="", current="", body_class=""):
    name = site.get("title", "culpfiction")
    full = name if title == name else f"{title} | {name}"
    desc = desc or site.get("description", "")
    cls = f' class="{body_class}"' if body_class else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:image" content="{esc(site.get("url", "").rstrip("/"))}/images/share.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/images/icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
<meta name="theme-color" content="#0c0c0d">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="/style.css">
<script src="/site.js" defer></script>
</head>
<body{cls}>
<a class="skip" href="#main">Skip to content</a>
{site_header(site, current)}
<main id="main">
{content}
</main>
{site_footer(site)}
</body>
</html>
"""


def card(p, cats):
    tags = " · ".join(esc(t) for t in p["tags"][:2])
    data_cats = " ".join(cats)
    frames = f' data-frames="{esc(" ".join(p["frames"]))}"' if p.get("frames") else ""
    preview = ""
    if p["preview"]:
        preview = (f'<video class="card-preview" src="/{esc(p["preview"].lstrip("/"))}" muted loop playsinline '
                   f'preload="none" aria-hidden="true"></video>')
    return f"""<li class="card" data-cats="{data_cats}"{frames}>
  <a href="/{p['slug']}/">
    <span class="card-media"><img src="{esc(p['card_src'])}" alt="" loading="lazy">{preview}</span>
    <span class="card-text"><span class="card-title">{esc(p['title'])}</span><span class="card-tags">{tags}</span></span>
  </a>
</li>"""


def project_cats(p, categories):
    tags = {t.lower() for t in p["tags"]}
    return [slugify(label).lower() for label, members in categories if tags & members]


def grid(projects, categories, with_filters=False):
    filters = ""
    if with_filters and categories:
        used = {c for p in projects for c in project_cats(p, categories)}
        buttons = ['<button type="button" class="chip" aria-pressed="true" data-filter="all">All</button>']
        for label, _ in categories:
            key = slugify(label).lower()
            if key in used:
                buttons.append(f'<button type="button" class="chip" aria-pressed="false" data-filter="{key}">{esc(label)}</button>')
        filters = f'<div class="filters" role="group" aria-label="Filter work" hidden>{"".join(buttons)}</div>'
    cards = "\n".join(card(p, project_cats(p, categories)) for p in projects)
    return filters, f'<ul class="grid">\n{cards}\n</ul>'


# ---------------------------------------------------------------- pages
def png_size(path):
    """Width and height of a PNG, read from its header (no image library needed)."""
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def client_logo(name):
    """(src, display height) for a client's logo file, or None. Wide logos are
    shown shorter and compact ones taller, so they all look about the same size."""
    for ext in (".svg", ".png"):
        f = IMG_DIR / "clients" / f"{slugify(name).lower()}{ext}"
        if f.exists():
            height = 34
            if ext == ".png":
                w, h = png_size(f)
                height = round(max(28, min(54, 56 * (w / h) ** -0.4)))
            return f"/images/clients/{f.name}", height
    return None


def home_page(site, projects, categories, reel):
    clients = []
    for c in split_list(site.get("clients")):
        logo = client_logo(c)
        clients.append(f'<li><img src="{logo[0]}" alt="{esc(c)}" style="height:{logo[1]}px"></li>'
                       if logo else f"<li>{esc(c)}</li>")
    client_strip = ""
    if clients:
        client_strip = (f'<section class="clients" aria-label="Selected clients"><div class="wrap">'
                        f'<ul>{"".join(clients)}</ul></div></section>')

    hero_img = site.get("hero_src", "")
    media = f'<img class="hero-media" src="{esc(hero_img)}" alt="">' if hero_img else ""
    if site.get("hero_video"):
        sources = ""
        if site.get("hero_video_small"):
            sources += (f'<source src="/{esc(site["hero_video_small"].lstrip("/"))}" type="video/mp4" '
                        f'media="(max-width: 800px)">')
        sources += f'<source src="/{esc(site["hero_video"].lstrip("/"))}" type="video/mp4">'
        media = (f'<video class="hero-media" poster="{esc(hero_img)}" autoplay muted loop playsinline '
                 f'preload="auto" aria-hidden="true">{sources}</video>')

    reel_btn = reel_dialog = ""
    if reel:
        info = video_info(first_video(reel["body"]) or "")
        if info:
            reel_btn = (f'<a class="btn btn-primary" href="/{reel["slug"]}/" data-reel="{esc(info[0])}">'
                        f'{PLAY_SVG}Watch the reel</a>')
            reel_dialog = ('<dialog class="reel-dialog" aria-label="Reel">'
                           '<button type="button" class="reel-close" aria-label="Close">&times;</button>'
                           '<div class="reel-frame"></div></dialog>')

    lines = split_list(site.get("tagline", site.get("description", "")), "|")
    tagline_html = "".join(f'<span class="line">{esc(l)}</span>' for l in lines)

    filters, cards = grid(projects, categories, with_filters=True)
    return f"""<section class="hero">
{media}
<div class="hero-shade"></div>
<div class="wrap hero-text">
<p class="eyebrow">{esc(site.get("eyebrow", ""))}</p>
<h1>{tagline_html}</h1>
<div class="hero-actions">{reel_btn}<a class="btn btn-ghost" href="#work">See the work</a></div>
</div>
</section>
{client_strip}
<section class="wrap work" id="work">
<div class="section-head"><h2>Work</h2>{filters}</div>
{cards}
</section>
{reel_dialog}"""


def project_page(p, prev, nxt):
    meta = [(k, p[k.lower()]) for k in ("Role", "Client", "Year") if p[k.lower()]]
    meta_html = ""
    if meta:
        meta_html = '<dl class="meta">' + "".join(
            f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in meta) + "</dl>"
    tags = " · ".join(f'<a href="/filter/{tag_slug(t)}/">{esc(t)}</a>' for t in p["tags"])
    pager = '<nav class="pager wrap" aria-label="More projects">'
    if prev:
        pager += f'<a href="/{prev["slug"]}/"><span>&larr; Previous</span><strong>{esc(prev["title"])}</strong></a>'
    if nxt:
        pager += f'<a class="next" href="/{nxt["slug"]}/"><span>Next &rarr;</span><strong>{esc(nxt["title"])}</strong></a>'
    pager += "</nav>"
    return f"""<article class="project wrap">
<a class="back" href="/#work">&larr; All work</a>
<header class="project-head">
<div>{f'<p class="eyebrow">{tags}</p>' if tags else ""}<h1>{esc(p['title'])}</h1></div>
{meta_html}
</header>
<div class="project-body">
{p['html']}
</div>
</article>
{pager}"""


def about_page(site, meta, body):
    photo = meta.get("image_src", "")
    photo_html = f'<img class="about-photo" src="{esc(photo)}" alt="">' if photo else ""
    services = "".join(f"<li>{esc(s)}</li>" for s in split_list(site.get("services")))
    clients = "".join(f"<li>{esc(c)}</li>" for c in split_list(site.get("clients_full")))
    lists = ""
    if services:
        lists += f'<section><h2 class="eyebrow muted">What I do</h2><ul class="big-list">{services}</ul></section>'
    if clients:
        lists += f'<section><h2 class="eyebrow muted">Clients &amp; studios</h2><ul class="plain-list">{clients}</ul></section>'
    email = site.get("email", "")
    links = "".join(f"<li>{l}</li>" for l in social_links(site))
    if email or links or site.get("phone"):
        mail = (f'<p><a class="accent" href="mailto:{obfuscate(email)}">{obfuscate(email)}</a></p>'
                if email else "")
        phone = site.get("phone", "")
        if phone:
            digits = re.sub(r"[^0-9+]", "", phone)
            mail += f'<p class="phone"><a href="tel:{digits}">{esc(phone)}</a></p>'
        links = links.replace('>Instagram</a>', '>Instagram <span class="muted">· DMs open</span></a>')
        lists += (f'<section id="get-in-touch"><h2 class="eyebrow muted">Get in touch</h2>{mail}'
                  f'<ul class="plain-list">{links}</ul></section>')
    return f"""<div class="wrap about">
<div class="about-top">
{photo_html}
<div class="about-text">
<p class="eyebrow">Contact</p>
<h1>{esc(meta.get("heading", "About"))}</h1>
<div class="prose">{render_body(body, "about")}</div>
</div>
</div>
{f'<div class="about-lists">{lists}</div>' if lists else ""}
</div>"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def card_image(p):
    """The image for the work grid: the card: field if set, otherwise the
    hand-picked thumbnail carried over from Cargo."""
    if p["card"]:
        return localize(p["card"], f"card-{p['slug']}")
    return p["thumb_src"]


def hover_frames(p):
    """Stills that flip while a card is hovered, for projects without a
    preview clip: static/images/frames/<slug>-1.jpg, -2.jpg, ... in order."""
    if p["preview"]:
        return []
    files = sorted((STATIC / "images" / "frames").glob(f"{p['slug']}-*.jpg"),
                   key=lambda f: int(re.search(r"-(\d+)$", f.stem).group(1)))
    return [f"/images/frames/{f.name}" for f in files]


def build():
    site = load_site()
    everything = load_projects()
    projects = [p for p in everything if not p["hidden"]]
    print(f"Building {len(projects)} projects ({len(everything) - len(projects)} hidden)")

    if site.get("logo"):
        site["logo_path"] = localize(site["logo"], "header")

    categories = []
    for part in split_list(site.get("categories"), ";"):
        if ":" in part:
            label, tags = part.split(":", 1)
            categories.append((label.strip(), {t.lower() for t in split_list(tags)}))

    # Hidden projects get their images saved too, so they're kept even
    # after the old host goes away; they just aren't published.
    for p in everything:
        thumb = p["thumb"]
        if not thumb:
            m = YT.search(first_video(p["body"]) or "")
            thumb = f"https://img.youtube.com/vi/{m.group(1)}/mqdefault.jpg" if m else ""
        p["thumb_src"] = localize(thumb, f"thumb-{p['slug']}") or "/images/placeholder.svg"
        p["html"] = render_body(p["body"], p["slug"], p["title"])
    for p in projects:
        p["card_src"] = card_image(p)
        p["frames"] = hover_frames(p)

    reel = next((p for p in projects if p["featured"]), None)
    # The featured reel plays from the hero, so it isn't repeated in the work grid.
    work = [p for p in projects if p is not reel]
    if site.get("hero_image"):
        site["hero_src"] = localize(site["hero_image"], "hero")
    elif reel:
        m = YT.search(first_video(reel["body"]) or "")
        if m:
            site["hero_src"] = localize(f"https://i.ytimg.com/vi/{m.group(1)}/maxresdefault.jpg", "hero",
                                        fallbacks=[yt_still(m.group(1))])

    # Download every image before static/ is copied into public/.
    about = None
    about_file = CONTENT / "about.md"
    if about_file.exists():
        meta, body = read_meta(about_file.read_text(encoding="utf-8"))
        if meta.get("image"):
            meta["image_src"] = localize(meta["image"], "about")
        about = (meta, body)

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)

    write(OUT / "index.html", page(site, site.get("title", "culpfiction"),
                                   home_page(site, work, categories, reel), current="work", body_class="home"))

    for p in projects:
        desc = " ".join(re.sub(r"<[^>]+>", " ", p["html"]).split())[:160]
        i = work.index(p) if p in work else -1
        prev = work[i - 1] if i > 0 else None
        nxt = work[i + 1] if 0 <= i < len(work) - 1 else (work[0] if i == -1 and work else None)
        write(OUT / p["slug"] / "index.html", page(site, p["title"], project_page(p, prev, nxt), desc))

    if about:
        meta, body = about
        about = page(site, meta.get("title", "Contact"), about_page(site, meta, body), current="contact")
        write(OUT / "contact" / "index.html", about)
        write(OUT / "Contact" / "index.html", about)  # the old Cargo address
        write(OUT / "about" / "index.html", about)

    tags = {}
    for p in work:
        for t in p["tags"]:
            tags.setdefault(t, []).append(p)
    for t, ps in tags.items():
        _, cards = grid(ps, categories)
        body = (f'<section class="wrap work"><a class="back" href="/#work">&larr; All work</a>'
                f'<div class="section-head"><h1>{esc(t)}</h1></div>{cards}</section>')
        write(OUT / "filter" / tag_slug(t) / "index.html", page(site, t, body))

    _, cards = grid(work, categories)
    write(OUT / "404.html", page(site, "Not found",
          f'<section class="wrap work"><div class="section-head"><h1>Page not found</h1></div>'
          f'<p class="lead">That page may have moved. Here is all the work instead.</p>{cards}</section>'))
    base = site.get("url", "").rstrip("/")
    if base:
        paths = ["/", "/contact/"] + [f"/{p['slug']}/" for p in projects]
        urls = "\n".join(f"  <url><loc>{esc(base + u)}</loc></url>" for u in paths)
        write(OUT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
              f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
        write(OUT / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")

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
