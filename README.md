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

* Paste a YouTube or Vimeo link on its own line and it becomes an embedded player.
* `thumb:` is optional. Put an image in `static/images/` and write `images/name.jpg`. If you leave it blank, the project uses the first YouTube video's thumbnail. Images look best at 640×420.
* The page address comes from the file name: `22-My-New-Project.md` becomes `/My-New-Project/`.
* Add `hidden: yes` to hide a project, or `featured: yes` to make it the video at the top of the homepage.
* Site name, description and contact email are in `content/site.txt`.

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
