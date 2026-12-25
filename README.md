# tipt-site

Static website for **tipt.com.au** (TIPT, Trauma Informed Practice Training),
hosted on GitHub Pages. It replaces the old WordPress/Divi site.

The site is built by **Jekyll** (which GitHub Pages runs natively, no extra
config needed). There's no CMS — every page is still a plain `.html` file you
edit directly — but the header, footer, `<head>` block and newsletter band now
live once each in `_includes/`, instead of being copy-pasted into every page.
The design comes from
[tanyahallett-site](https://github.com/tipt-group/tanyahallett-site), and
`css/style-v7.css` plus both scripts in `js/` are shared with that site.

> **Status: pre-cutover.** No `CNAME` file yet, `robots.txt` blocks all
> crawlers, and every page inherits `<meta name="robots" content="noindex, nofollow">`
> from `_includes/head.html`. See [Cutover](#cutover).

## What's where

| Path | What it is |
| --- | --- |
| `index.html` | Home |
| `solutions/index.html`, `solutions/<slug>.html` | Solutions overview + 9 problem-area pages |
| `industries/index.html`, `industries/<slug>.html` | Industries overview + detail pages (incl. `defence.html`) |
| `frameworks.html` | TIPT's 6 named proprietary frameworks + HOP/Learning Teams (flagged "emerging capability") |
| `training.html` | Training & Advisory: `#in-person`, `#self-paced`, `#advisory`, `#work-with-us` |
| `training/<slug>.html` | One page per in-person course |
| `knowledge-hub/index.html` | Knowledge Hub (placeholder — published papers/frameworks; blog migration is a later phase) |
| `about.html` | About TIPT — bio, "Our approach", keynote speaking (`#keynote-topics`), "In the media" |
| `blog.html`, `blog/<slug>.html` | Existing blog index and posts (to be folded into the Knowledge Hub later) |
| `contact.html` | Contact form (Formspree) + direct details |
| `thank-you.html` | Shown after a newsletter sign-up (not in sitemap, disallowed in live robots.txt) |
| `404.html` | Not-found page (uses root-absolute links on purpose: GitHub serves it at any path) |
| `_config.yml` | Jekyll config — `exclude:` list, site `url`, markdown engine |
| `_layouts/default.html` | The one page layout: `{% include head.html %}` → header → `{{ content }}` → footer → scripts |
| `_includes/head.html` | Shared `<head>`: title/description/canonical/OG/Twitter from front matter, fonts, both stylesheets, pre-cutover `noindex` |
| `_includes/header.html` | Site nav — active link driven by each page's `nav_active` front matter |
| `_includes/footer.html` | Shared footer |
| `_includes/newsletter.html` | Newsletter band — included on every page except `thank-you.html`/`404.html` (`newsletter: false` front matter) |
| `_includes/icon.html` | Inline SVG icon set (`{% include icon.html name="shield" %}`), used across the new cards/strips |
| `css/style-v7.css` | Shared design system. **Don't edit here.** Change it in tanyahallett-site and copy it across so both sites stay identical |
| `css/tipt.css` | TIPT-only additions (course/blog cards, new-nav/hero/industry-strip/framework components, blog prose, newsletter band, footer acknowledgement) |
| `js/main-v2.js` | Mobile nav, contact form submit, video facades, `?topic=` pre-fill (`TOPIC_LABELS`) |
| `js/mailchimp-signup-v2.js` | Mailchimp newsletter form submit (JSONP, then redirect to `data-success-url`) |
| `images/` | Optimised site images (`blog/`, `courses/`, `self-paced/`, `media/`) |
| `downloads/` | Brochure and quad chart PDFs |
| `sitemap.xml`, `robots.txt` | SEO |
| `redirects.csv` | 301 map — old WordPress URLs **and** any internal URL that's since moved (e.g. `defence.html` → `industries/defence.html`) |
| `about/`, `blogs/`, `courses/`, `academy/`, `defence/`, `keynote-speaking/`, … `index.html` | Redirect stubs for old URLs (see [Redirects](#redirects)). These are deliberately plain, dependency-free HTML — **not** converted to the Jekyll layout |
| `defence.html`, `keynote.html` | Now redirect stubs too (content moved into `industries/defence.html` and `about.html#keynote-topics` as part of the 2026 nav restructure) |
| `_export/` | Full crawl of the old site (not published — Jekyll skips `_` folders) |

## Editing

Edit the HTML in any text editor, or directly on GitHub (pencil icon → *Commit changes*).

**To change the nav, footer, `<head>` block or newsletter band, edit the one
file in `_includes/` — it applies to every page automatically.** You don't
need to find-and-replace across `.html` files for that anymore.

Every "real" content page (not a redirect stub) starts with Jekyll front matter:

```yaml
---
layout: default
nav_active: solutions   # which nav link gets class="active" — see _includes/header.html for the keys
title: "Page Title | TIPT"
description: "~155 character meta description."
extra_head: |            # optional: page-specific JSON-LD (breadcrumbs, schema, etc.)
  <script type="application/ld+json">
  { ... }
  </script>
---
```

`canonical` and `og_image` default sensibly (canonical to `site.url` + the
page's own path; `og_image` to `/images/og-default.jpg`) — only set them if a
page needs something different. All links and image paths on converted pages
are **root-absolute** (`/css/tipt.css`, `/images/...`, `/solutions/index.html`),
not relative — this matters now that pages live at varying depths
(`solutions/`, `industries/`).

A page newly drafted as part of the 2026 redesign (not yet reviewed by Tanya)
has an HTML comment `<!-- DRAFT: Tanya to review -->` right after its front
matter. Remove the comment once the copy is signed off.

### Add a blog post

1. Copy an existing file in `blog/` to `blog/<new-slug>.html` (lowercase, hyphens).
2. Update the front matter: `title`, `description`, and the `BlogPosting`
   JSON-LD in `extra_head` (`headline`, `description`, `image`,
   `datePublished`, `dateModified`, `mainEntityOfPage`).
3. Replace the `<h1>`, the date (`<time datetime="YYYY-MM-DD">`), the image and
   the body inside `<div class="prose">`. Use `<h2>`/`<h3>`, `<p>`, `<ul>`, `<blockquote>`.
4. Add the image as `images/blog/<new-slug>.jpg`, about 1600px wide and under 300 KB.
5. Fix the *Previous/Next article* links at the bottom of the new post and of its neighbour.
6. Add a card to the top of the grid in `blog.html`. If it's one of the three
   newest posts, update the cards on `index.html` too. Add it to the `Blog` JSON-LD in `blog.html`.
7. Add a `<url>` to `sitemap.xml`.

(Note: `blog/*.html` haven't been converted to the `_includes`/front-matter
pattern yet — they still carry their own copy-pasted head/header/footer, same
as before. They'll move over when the Knowledge Hub migration happens.)

### Add or change a course

* **In-person:** copy a file in `training/`, edit it, then add a card to the
  `#in-person` grid in `training.html` and a `<url>` to `sitemap.xml`. To have
  *Enquire About This Course* pre-fill the contact form, add
  `'<slug>': '<Course title>'` to `TOPIC_LABELS` in `js/main-v2.js`.
* **Self-paced:** these are sold on LearnWorlds (`https://tipt.learnworlds.com/course/<slug>`).
  Add a card to the `#self-paced` grid in `training.html` that links there. There are no local detail pages.

(`training/*.html` also haven't been converted to `_includes` yet, same reason as blog posts.)

### Add a Solution, Industry or Framework

Copy an existing page in `solutions/` or `industries/` as a starting template
— they all follow the same section structure (problem → why it matters → how
TIPT helps → FAQs → CTA for Solutions; hero → where we help → CTA for
Industries). Add a card linking to it from the relevant index page
(`solutions/index.html`, `industries/index.html`) and from `index.html`'s
challenge-grid / industry-strip if it should appear on the homepage. Add a
`<url>` to `sitemap.xml`.

### Contact form

`contact.html` posts to Formspree (`https://formspree.io/f/maewnrov`, the same form
tanyahallett.com uses), with subject "New enquiry from tipt.com.au". If you want
TIPT enquiries in a separate Formspree form, create one and replace the `action`.
Check that Formspree allows the `tipt.com.au` domain (and the github.io staging domain while testing).

### Newsletter (Mailchimp)

The newsletter band (`_includes/newsletter.html`), included on every page
except `thank-you.html` and `404.html` (set `newsletter: false` in a page's
front matter to opt out), posts to the TIPT Mailchimp audience
(`tipt.us11.list-manage.com`, `u=75c409ced55f7915703501ae9`, `id=2dacdcd82e`).
It collects `FNAME` and `EMAIL`, then redirects to `thank-you.html`.
To tag sign-ups, add `<input type="hidden" name="tags" value="<tag id>">` to the
form (tanyahallett.com's Insights form uses this for its download list). To
change the audience, update the `action` URL **and** the honeypot field name
(`b_<u>_<id>`) — now just once, in `_includes/newsletter.html`.

## Publishing

GitHub Pages deploys from `main` (repo **Settings → Pages → Deploy from a branch → `main` / root**)
and builds the site with Jekyll automatically. Every push to `main` is live a minute or so later.

Preview locally with Jekyll (needs Ruby + the `jekyll` gem):

```sh
bundle exec jekyll serve   # or: jekyll serve
# then open http://localhost:4000
```

If you don't have Jekyll installed system-wide, you can install it into a
project-local path without touching anything outside this repo:

```sh
mkdir -p .gem
GEM_HOME="$PWD/.gem" GEM_PATH="$PWD/.gem" HOME="$PWD/.gem/home" gem install jekyll bundler --no-document
GEM_HOME="$PWD/.gem" GEM_PATH="$PWD/.gem" HOME="$PWD/.gem/home" "$PWD/.gem/bin/jekyll" build
python3 -m http.server 8000 --directory _site   # then open http://localhost:8000
```

`.gem/` and `_site/` are gitignored — they're local build artifacts, not part of the published source.

Before pushing, run the link/markup checker (it understands the site's
root-absolute links and skips `_includes`/`_layouts` partials, the `.gem`
cache and `_site` build output):

```sh
python3 _export/tools/check.py .
```

## Redirects

GitHub Pages can't send real HTTP 301s. Old URLs — both the original
WordPress ones and any internal URL that's since moved as the site's been
restructured — are handled in two layers:

1. **Redirect stubs (always on).** Each old URL such as `/about/`,
   `/blogs/youth-at-risk/`, or `/defence.html` (moved to
   `/industries/defence.html` in the 2026 redesign) has an `index.html` or
   `.html` file that sends the visitor to the new page instantly
   (`meta refresh` + `location.replace`), with `noindex` and a `canonical` to
   the new URL. Search engines treat this as a permanent redirect, but more
   slowly than a real 301.
2. **True 301s (recommended at cutover).** `redirects.csv` lists every old URL
   (pages, posts, courses, self-paced courses, archive pages, PDF brochures,
   feeds, old sitemaps, and internally-moved pages) with its new target. If
   DNS for tipt.com.au goes through Cloudflare, import the CSV as a **Bulk
   Redirect List** (Rules → Redirect Rules → Bulk Redirects; keep "preserve
   query string" on). The PDFs and feeds in the CSV have no stub, so they need
   this edge layer to redirect.

When you rename or remove a page, add a row to `redirects.csv` and create a stub at the old path.

## Cutover

When the new site is ready to replace WordPress:

1. Add a `CNAME` file containing exactly `tipt.com.au`, push, and in **Settings → Pages**
   set the custom domain and tick **Enforce HTTPS** once the certificate is issued.
2. Point DNS at GitHub Pages: apex `A` records `185.199.108.153`, `185.199.109.153`,
   `185.199.110.153`, `185.199.111.153` (plus the `AAAA` equivalents), and
   `www` as a `CNAME` to `<org>.github.io`. If you use Cloudflare, load `redirects.csv` as Bulk Redirects.
3. Remove the pre-cutover `noindex` — now just **one edit, in `_includes/head.html`**:
   delete the `<!-- PRE-CUTOVER: remove the robots meta tag below at launch -->`
   comment and the `<meta name="robots" content="noindex, nofollow">` line
   beneath it. (Redirect stubs keep their own plain `noindex`, which is correct
   and unaffected by this.)
4. Replace `robots.txt` with its commented "LIVE" block (Allow all, disallow `thank-you.html`, `Sitemap:` line).
5. Update every `<lastmod>` in `sitemap.xml` to the launch date. In Google Search Console,
   submit `https://tipt.com.au/sitemap.xml` and use URL Inspection on a few old URLs to confirm they redirect.
6. Only after the new site is live, cancel the WordPress hosting. The old media library
   is preserved in `_export/wp-uploads/`.

## `_export/`: crawl of the old site

Captured 10 November 2026 from the live WordPress site via its sitemaps and REST API.

* `url-inventory.csv`: every published URL (8 pages, 11 blog posts, 13 in-person courses, 5 self-paced courses, 3 archives).
* `wp-json/`: raw REST API exports (full HTML content of every page, post and course, plus the media library).
* `text/`: readable text dump of each rendered page (headings, copy, links, images).
* `wp-uploads/`: original images and PDFs, in WordPress's year/month folders.
* `tools/`: `build.py`, the one-off generator that produced the first version of
  this site from the crawl (kept for reference; don't re-run it over edited pages),
  `extract.py` (text dumps) and `check.py` (link/markup checker).
