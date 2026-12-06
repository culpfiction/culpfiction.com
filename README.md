# culpfiction.com

## Adding or editing a project

Each project is one text file in `content/projects/`. The number at the front sets the order on the page.

```
title: My New Project
tags: motion design, editing
thumb: images/my-thumb.jpg
---
https://www.youtube.com/watch?v=XXXXXXXXXXX

A paragraph of description. Blank lines start a new paragraph,
and a single line break stays a line break, which is handy for credits.

## A sub-heading

**Bold text**, [a link](https://example.com), ![an image](images/photo.jpg)

https://vimeo.com/123456789
```

* Paste a YouTube or Vimeo link on its own line and it becomes a video. Pages show a still with a play button, and the player only loads when clicked, so pages open fast.
* The page address comes from the file name: `22-My-New-Project.md` becomes `/My-New-Project/`.
* Add `hidden: yes` to hide a project. `featured: yes` makes it the reel that the homepage's "Watch the reel" button plays.

Optional fields, all one line each above the `---`:

* `role:`, `client:`, `year:` show as a details row next to the project title.
* `card:` is the image for the homepage grid (1280×840 or larger, the same 32:21 shape as the old thumbnails). Leave it out and the hand-picked `thumb-<name>` image from Cargo is used.
* `preview:` is a short silent clip, e.g. `images/clips/stormgate.mp4`, that plays when someone hovers the card. Keep it 3–5 seconds, 16:9, under about 2 MB.
* `thumb:` is the old small thumbnail, only used when there's no video still.

## Site settings (`content/site.txt`)

* `tagline:` and `eyebrow:` are the big headline and the small blue line above it on the homepage. Split the headline into lines with `|`.
* `hero_image:` sets the homepage background image. Leave it out to use the reel's video still. `hero_video:` plays a silent looping clip there instead, and `hero_video_small:` is a 1280×720 copy that phones get. Both live in `static/video/`.
* `clients:` is the strip under the hero. To show a logo instead of a name, put `static/images/clients/<name>.svg` (or `.png`) in place, e.g. `frost-giant.svg` for "Frost Giant". White logos suit the dark background.
* `clients_full:` and `services:` are the lists on the About page.
* `categories:` sets the filter buttons on the homepage: `Label: tag, tag; Label: tag`.
* `email:` and `links:` (`Name=url; Name=url`) appear in the footer and on the About page.

The Contact page (at /contact/; the old /about/ and /Contact/ addresses show it too) uses the text and photo in `content/about.md`.

Add a `preview:` clip to a project to have it play when its card is hovered.

Then run `python build.py` again.

## Putting it online (GitHub Pages)

The site publishes itself. Every push to `main` runs `.github/workflows/publish.yml`, which
builds the site and deploys the `public/` folder to GitHub Pages, a minute or two after the push.
You can watch each run under the repo's **Actions** tab.

To change the site: edit `content/`, push to `main`, done.

### One-time setup

1. GitHub repo → **Settings → Pages** → Source: **GitHub Actions**.
   Custom domain: `culpfiction.com`, then tick **Enforce HTTPS** once it lets you.
2. Porkbun → Domain Management → culpfiction.com → **DNS**: remove the old Cargo / parking records for
   the root and `www`, then add:

   | Type  | Host  | Answer                  |
   |-------|-------|-------------------------|
   | A     | (blank) | 185.199.108.153       |
   | A     | (blank) | 185.199.109.153       |
   | A     | (blank) | 185.199.110.153       |
   | A     | (blank) | 185.199.111.153       |
   | CNAME | www   | culpfiction.github.io   |
