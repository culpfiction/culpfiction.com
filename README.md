# culpfiction.com

Your old Cargo site rebuilt as a plain static website: 21 projects, all the text, tags, thumbnails and YouTube/Vimeo videos. It builds to ordinary HTML files with no database, no monthly fee and nothing to keep updated.
The old page addresses still work (culpfiction.com/Stormgate, /filter/motion-design and so on), so links people already have won't break.

## First run (do this BEFORE you cancel Cargo)

1. Install Python 3 if you don't have it (python.org). Nothing else is needed.
2. Open a terminal in this folder and run:

       python build.py --serve

   The first build downloads your thumbnails and logo from Cargo into `static/images/`,
   so they belong to you from then on. Open http://localhost:8000 to preview. Press Ctrl+C to stop.
3. Check that the output lists no "could not download" lines. If it does, run the build again.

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

## Putting it online (Porkbun)

The site publishes itself. Every push to `main` runs `.github/workflows/publish.yml`, which
builds the site and puts the finished `public/` folder on the `live` branch.
Porkbun Static Hosting is connected to the `live` branch, so the site updates a minute or two after each push.

To change the site: edit `content/`, push to `main`, done. You can check the run under the repo's **Actions** tab.

One-time Porkbun setup (already done once it's live): Domain Management → culpfiction.com →
Static Hosting → GitHub Connect → connect → pick this repo → branch **live**.
