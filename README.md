# tipt-site

Static website for **tipt.com.au** (TIPT, Trauma Informed Practice Training),
hosted on GitHub Pages. It replaces the old WordPress/Divi site.

There is no build step and no CMS: every page is a plain `.html` file you edit
directly. The design comes from
[tanyahallett-site](https://github.com/tipt-group/tanyahallett-site), and
`css/style-v7.css` plus both scripts in `js/` are shared with that site.

> **Status: pre-cutover.** No `CNAME` file yet, `robots.txt` blocks all
> crawlers, and every page has `<meta name="robots" content="noindex, nofollow">`.
> See [Cutover](#cutover).

## What's where

| Path | What it is |
| --- | --- |
| `index.html` | Home |
| `about.html` | About Us (incl. "In the media") |
| `keynote.html` | Keynote speaking, topics `#resilience-in-japan`, `#gen-z`, … |
| `defence.html` | Defence training & consulting, brochure downloads |
| `training.html` | Training Courses: `#in-person`, `#self-paced`, `#work-with-us` |
| `training/<slug>.html` | One page per in-person course |
| `blog.html`, `blog/<slug>.html` | Blog index and posts |
| `contact.html` | Contact form (Formspree) + direct details |
| `thank-you.html` | Shown after a newsletter sign-up (not in sitemap, disallowed in live robots.txt) |
| `404.html` | Not-found page (uses root-absolute links on purpose: GitHub serves it at any path) |
| `css/style-v7.css` | Shared design system. **Don't edit here.** Change it in tanyahallett-site and copy it across so both sites stay identical |
| `css/tipt.css` | TIPT-only additions (course/blog cards, blog prose, newsletter band, footer acknowledgement) |
| `js/main-v2.js` | Mobile nav, contact form submit, video facades, `?topic=` pre-fill (`TOPIC_LABELS`) |
| `js/mailchimp-signup-v2.js` | Mailchimp newsletter form submit (JSONP, then redirect to `data-success-url`) |
| `images/` | Optimised site images (`blog/`, `courses/`, `self-paced/`, `media/`) |
| `downloads/` | Brochure and quad chart PDFs |
| `sitemap.xml`, `robots.txt` | SEO |
| `redirects.csv` | 301 map from old WordPress URLs to new URLs |
| `about/`, `blogs/`, `courses/`, `academy/`, … `index.html` | Redirect stubs for old WordPress URLs (see [Redirects](#redirects)) |
| `_export/` | Full crawl of the old site (not published, because Jekyll skips `_` folders) |

## Editing

Edit the HTML in any text editor, or directly on GitHub (pencil icon → *Commit changes*).
Pages share the same header, footer and newsletter band, but they're copied into
every file rather than included. **To change the nav or footer, find-and-replace
across all `.html` files** (excluding the redirect stubs in old-URL folders).
Pages in `training/` and `blog/` use `../` in front of every local link.

### Every page needs the standard `<head>` block

Copy it from a neighbouring page and update the **title, meta description,
canonical, `og:*` / `twitter:*` tags and JSON-LD**. Canonical and `og:url` are
always absolute `https://tipt.com.au/...` URLs. Keep descriptions to about 155
characters.

### Add a blog post

1. Copy an existing file in `blog/` to `blog/<new-slug>.html` (lowercase, hyphens).
2. Update the `<head>` block: title, description, canonical, og/twitter, and
   `article:published_time`. In the `BlogPosting` JSON-LD, update `headline`,
   `description`, `image`, `datePublished`, `dateModified` and `mainEntityOfPage`.
3. Replace the `<h1>`, the date (`<time datetime="YYYY-MM-DD">`), the image and
   the body inside `<div class="prose">`. Use `<h2>`/`<h3>`, `<p>`, `<ul>`, `<blockquote>`.
4. Add the image as `images/blog/<new-slug>.jpg`, about 1600px wide and under 300 KB.
5. Fix the *Previous/Next article* links at the bottom of the new post and of its neighbour.
6. Add a card to the top of the grid in `blog.html`. If it's one of the three
   newest posts, update the cards on `index.html` too. Add it to the `Blog` JSON-LD in `blog.html`.
7. Add a `<url>` to `sitemap.xml`.

### Add or change a course

* **In-person:** copy a file in `training/`, edit it, then add a card to the
  `#in-person` grid in `training.html` and a `<url>` to `sitemap.xml`. To have
  *Enquire About This Course* pre-fill the contact form, add
  `'<slug>': '<Course title>'` to `TOPIC_LABELS` in `js/main-v2.js`.
* **Self-paced:** these are sold on LearnWorlds (`https://tipt.learnworlds.com/course/<slug>`).
  Add a card to the `#self-paced` grid in `training.html` that links there. There are no local detail pages.

### Contact form

`contact.html` posts to Formspree (`https://formspree.io/f/maewnrov`, the same form
tanyahallett.com uses), with subject "New enquiry from tipt.com.au". If you want
TIPT enquiries in a separate Formspree form, create one and replace the `action`.
Check that Formspree allows the `tipt.com.au` domain (and the github.io staging domain while testing).

### Newsletter (Mailchimp)

The newsletter band above the footer on every page (except the thank-you and 404 pages) posts to
the TIPT Mailchimp audience (`tipt.us11.list-manage.com`, `u=75c409ced55f7915703501ae9`,
`id=2dacdcd82e`). It collects `FNAME` and `EMAIL`, then redirects to `thank-you.html`.
To tag sign-ups, add `<input type="hidden" name="tags" value="<tag id>">` to the form
(tanyahallett.com's Insights form uses this for its download list). To change
the audience, update the `action` URL **and** the honeypot field name
(`b_<u>_<id>`) in every page. Find-and-replace on `2dacdcd82e` does it.

## Publishing

GitHub Pages deploys from `main` (repo **Settings → Pages → Deploy from a branch → `main` / root**).
Every push to `main` is live a minute or so later.

Preview locally with:

```sh
python3 -m http.server 8000   # then open http://localhost:8000
```

Before pushing, run the link/markup checker:

```sh
python3 _export/tools/check.py .
```

## Redirects

GitHub Pages can't send real HTTP 301s. The old WordPress URLs are handled in two layers:

1. **Redirect stubs (always on).** Each old URL such as `/about/` or `/blogs/youth-at-risk/`
   has an `index.html` that sends the visitor to the new page instantly
   (`meta refresh` + `location.replace`), with `noindex` and a `canonical` to the new URL.
   Search engines treat this as a permanent redirect, but more slowly than a real 301.
2. **True 301s (recommended at cutover).** `redirects.csv` lists every old URL
   (pages, posts, courses, self-paced courses, archive pages, PDF brochures, feeds,
   old sitemaps) with its new target. If DNS for tipt.com.au goes through
   Cloudflare, import the CSV as a **Bulk Redirect List**
   (Rules → Redirect Rules → Bulk Redirects; keep "preserve query string" on).
   The PDFs and feeds in the CSV have no stub, so they need this edge layer to redirect.

When you rename or remove a page, add a row to `redirects.csv` and create a stub folder for the old path.

## Cutover

When the new site is ready to replace WordPress:

1. Add a `CNAME` file containing exactly `tipt.com.au`, push, and in **Settings → Pages**
   set the custom domain and tick **Enforce HTTPS** once the certificate is issued.
2. Point DNS at GitHub Pages: apex `A` records `185.199.108.153`, `185.199.109.153`,
   `185.199.110.153`, `185.199.111.153` (plus the `AAAA` equivalents), and
   `www` as a `CNAME` to `<org>.github.io`. If you use Cloudflare, load `redirects.csv` as Bulk Redirects.
3. Remove the pre-cutover `noindex` from every page:
   ```sh
   grep -rl 'PRE-CUTOVER: remove' --include='*.html' . | xargs sed -i '' \
     -e '/PRE-CUTOVER: remove/d' -e '/<meta name="robots" content="noindex, nofollow">/d'
   ```
   (On Linux, use `sed -i` without `''`.) The redirect stubs keep their own plain `noindex`, which is correct.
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
