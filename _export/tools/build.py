"""One-off generator for the tipt.com.au static site (output is hand-maintained HTML afterwards)."""
import json, re, os, sys, shutil, subprocess, html, csv
from datetime import date

SCR = sys.argv[1]          # scratchpad dir
OUT = sys.argv[2]          # repo dir
CRAWL = f'{SCR}/crawl'
REF = f'{SCR}/ref/tanyahallett-site-HEAD'
SITE = 'https://tipt.com.au'
TODAY = date.today().isoformat()
E = html.escape

def J(name): return json.load(open(f'{CRAWL}/json/{name}.json'))

# ---------------------------------------------------------------- images
IMG_DIMS = {}
def img(src_rel, dest, maxw=1600):
    """Copy+resize an upload (path relative to wp-content/uploads) into the site; returns site path."""
    s = f'{CRAWL}/uploads/{src_rel}'
    d = f'{OUT}/{dest}'
    os.makedirs(os.path.dirname(d), exist_ok=True)
    if not os.path.exists(d):
        if s.lower().endswith(('.jpg', '.jpeg')):
            subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '78', '-Z', str(maxw), s, '--out', d], check=True, capture_output=True)
        else:
            shutil.copy(s, d)
    out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', d], capture_output=True, text=True).stdout
    w, h = re.findall(r'pixel\w+: (\d+)', out)
    IMG_DIMS[dest] = (int(w), int(h))
    return dest

def wh(path):
    w, h = IMG_DIMS[path]
    return f'width="{w}" height="{h}"'

def up_rel(url):
    return re.sub(r'^https://tipt\.com\.au/wp-content/uploads/', '', url)

# ---------------------------------------------------------------- content
pages = {p['slug']: p for p in J('pages')}
media = {m['id']: m['source_url'] for m in J('media1')}

def clean_html(c):
    c = c.replace(' ', ' ')
    c = re.sub(r'<span[^>]*>|</span>', '', c)
    c = re.sub(r'<sup[^>]*>', '<sup>', c)
    c = re.sub(r'\s(style|class|id|data-[\w-]+)="[^"]*"', '', c)
    c = re.sub(r'<(em|strong)>\s*</\1>', '', c)
    c = re.sub(r'<p>\s*(&nbsp;)?\s*</p>', '', c)
    c = re.sub(r'<a href="(https?://(?!tipt\.com\.au)[^"]+)">', r'<a href="\1" target="_blank" rel="noopener noreferrer">', c)
    c = re.sub(r'\n{2,}', '\n', c)
    return '\n'.join('        ' + l for l in c.strip().splitlines())

def plain(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

def summary(s, n=155):
    s = plain(s).replace('[…]', '').replace('[&hellip;]', '').strip()
    if len(s) <= n: return s
    return s[:n].rsplit(' ', 1)[0].rstrip(',.;:') + '…'

def lsp(s):  # LEGO® SERIOUS PLAY® marks -> superscript
    return s.replace('®', '<sup>®</sup>').replace('<sup><sup>®</sup></sup>', '<sup>®</sup>')

# Blog posts
def post_desc(c):
    # Skip a leading content-warning paragraph so search snippets describe the article itself.
    paras = [plain(x) for x in re.findall(r'<p>([\s\S]*?)</p>', c)]
    paras = [x for x in paras if x and not x.lower().startswith('warning')]
    return summary(' '.join(paras))

posts = []
for b in sorted(J('blogs'), key=lambda x: x['date'], reverse=True):
    fm = media[b['featured_media']]
    slug = b['slug']
    dest = img(up_rel(fm), f'images/blog/{slug}.jpg')
    posts.append(dict(slug=slug, title=html.unescape(b['title']['rendered']), date=b['date'][:10],
                      modified=b['modified'][:10], body=clean_html(b['content']['rendered']),
                      excerpt=summary(b['excerpt']['rendered'], 200), desc=post_desc(b['content']['rendered']),
                      image=dest, old=b['link']))

# In-person courses (description from REST, facts from rendered Divi page)
def course_facts(slug):
    h = open(f'{CRAWL}/html/courses__{slug}.html', encoding='utf-8').read()
    def after(head):
        i = h.find(f'<h3>{head}</h3>')
        if i < 0: return ''
        m = re.search(r'et_pb_text_inner">([\s\S]*?)</div>\s*</div>', h[i + 20:])
        return m.group(1).strip() if m else ''
    def blurb(label):
        m = re.search(r'<h4 class="et_pb_module_header">([^<]*)</h4><div class="et_pb_blurb_description"><p>' + label, h)
        return html.unescape(m.group(1)).strip() if m else ''
    return dict(suitable=plain(after('This Course Is Suitable For')),
                outcomes=clean_html(after('After This Course You Will Be Able To')),
                duration=blurb('Course duration'), delivery=blurb('Delivery options'))

courses = []
for c in J('courses'):
    slug = c['slug']
    dest = img(up_rel(media[c['featured_media']]), f'images/courses/{slug}.jpg', 1280)
    title = html.unescape(c['title']['rendered'])
    title = {'LEGO Serious Play': 'LEGO® SERIOUS PLAY®'}.get(title, title)
    for a, b in [('Lego Serious Play', 'LEGO® SERIOUS PLAY®'), ('LEGO SERIOUS PLAY', 'LEGO® SERIOUS PLAY®')]:
        title = title.replace(a, b)
    f = course_facts(slug)
    courses.append(dict(slug=slug, title=title, body=clean_html(c['content']['rendered']),
                        desc=summary(c['content']['rendered']), excerpt=summary(c['content']['rendered'], 230),
                        image=dest, old=c['link'], modified=c['modified'][:10], **f))

# Self-paced (LearnWorlds)
academy = []
for a in J('academy'):
    slug = a['slug']
    dest = img(up_rel(media[a['featured_media']]), f'images/self-paced/{slug}.jpg', 1280)
    academy.append(dict(slug=slug, title=html.unescape(a['title']['rendered']), excerpt=summary(a['excerpt']['rendered'], 230),
                        image=dest, url=f'https://tipt.learnworlds.com/course/{slug}', old=a['link']))

# Static images
I = dict(
    logo=img('2023/12/cropped-Favicon.png', 'images/logo-mark.png'),
    wordmark=img('2023/12/tipt_logo_3-e1702988500625.png', 'images/tipt-logo.png'),
    tanya=img('2026/06/Tanya.jpg', 'images/tanya-hallett-with-mic.jpg'),
    tanya_stage=img('2025/08/Tanya-Services_.jpg', 'images/tanya-speaking-defence-connect.jpg'),
    keynote=img('2025/08/TIPT-Keynote.jpg', 'images/tanya-keynote-stage.jpg'),
    profile=img('2023/12/Tanya-Hallet-Profile-Main.jpg', 'images/tanya-hallett-profile.jpg', 1200),
    defence=img('2025/10/TIPT-Defence.jpg', 'images/tipt-defence-award.jpg'),
    team=img('2023/12/pexels-fauxels-3184398-scaled.jpg', 'images/og-default.jpg', 1200),
    mhfa=img('2024/01/MHFA-Accred.png', 'images/mhfa-accredited-instructor.png'),
    flags=img('2023/12/Flags.png', 'images/flags.png'),
    selfpaced=img('2026/01/self-paced-learning.jpg', 'images/self-paced-learning.jpg', 1024),
    pod1=img('2024/11/ab6765630000ba8aa32eec8c1e9b9643baf6793f.jpg', 'images/media/leading-beyond-limits.jpg'),
    pod2=img('2024/11/ab6765630000ba8afafd589b32e4514f6769fbba.jpg', 'images/media/triumph-beyond-trauma.jpg'),
    pod3=img('2024/11/ab6765630000ba8a83741336a2e426fac52c3740.jpg', 'images/media/unhoused-usa.jpg'),
)
shutil.copy(f'{CRAWL}/uploads/2023/12/cropped-Favicon.png', f'{OUT}/favicon.png')
os.makedirs(f'{OUT}/downloads', exist_ok=True)
for src, dst in [('2025/10/TIPT-Brochure-202511.pdf', 'downloads/tipt-brochure-2025-11.pdf'),
                 ('2025/10/TIPT-Quad-Chart-June2025.pdf', 'downloads/tipt-quad-chart-2025-06.pdf'),
                 ('2024/04/TIPT-Brochure-20240405.pdf', 'downloads/tipt-brochure-2024-04.pdf')]:
    shutil.copy(f'{CRAWL}/uploads/{src}', f'{OUT}/{dst}')

# YouTube thumbnails (local copies so pages don't hit YouTube until play)
VIDEOS = [
    ('NHPqAslmetY', 'WA Defence Review', 'Expo vignette: Trauma Informed Practice Training (TIPT) @ Indo Pacific 2025', '4 Dec 2025 · 2 min 37 sec'),
    ('h7y0O6HCoqQ', 'DDD Perth', 'Leading Gen Z', '16 Oct 2025 · 21 min 02 sec'),
    ('fE7IP3QqUko', 'Famous Interviews with Joe Dimino', 'Trauma Informed Practice Specialist, Mental Health Advocate, Speaker, Coach &amp; Teacher Tanya Hallett', '18 Oct 2024 · 21 min 25 sec'),
    ('keXgiraSzC8', 'KAJ Masterclass LIVE with Khudania Ajay', 'How to Create Psychological Safety in Our Workplaces with Tanya Hallett', '18 Oct 2024 · 31 min 18 sec'),
]
os.makedirs(f'{OUT}/images/media', exist_ok=True)
for vid in [v[0] for v in VIDEOS] + ['dZGkqgv3TUQ']:
    d = f'{OUT}/images/media/yt-{vid}.jpg'
    if not os.path.exists(d):
        subprocess.run(['curl', '-sfL', '-o', d, f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg'], check=True)
    IMG_DIMS[f'images/media/yt-{vid}.jpg'] = (480, 360)
# Higher-res poster for the speaker reel facade
d = f'{OUT}/images/speaker-reel-poster.jpg'
if not os.path.exists(d):
    r = subprocess.run(['curl', '-sfL', '-o', d, 'https://i.ytimg.com/vi/dZGkqgv3TUQ/maxresdefault.jpg'])
    if r.returncode: shutil.copy(f'{OUT}/images/media/yt-dZGkqgv3TUQ.jpg', d)
out = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', d], capture_output=True, text=True).stdout
IMG_DIMS['images/speaker-reel-poster.jpg'] = tuple(int(x) for x in re.findall(r'pixel\w+: (\d+)', out))

# ---------------------------------------------------------------- shared chrome
NAV = [('index.html', 'Home'), ('about.html', 'About Us'), ('keynote.html', 'Keynote'), ('defence.html', 'Defence'),
       ('training.html', 'Training Courses'), ('blog.html', 'Blog'), ('contact.html', 'Contact')]
EXT_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M7 17 17 7M9 7h8v8"/></svg>'

def head(path, title, desc, image, og_type='website', jsonld=None, extra=''):
    url = SITE + '/' + ('' if path == 'index.html' else path)
    p = '../' * path.count('/')
    t = E(title, quote=True); d = E(desc, quote=True)
    ld = f'\n<script type="application/ld+json">\n{json.dumps(jsonld, indent=2, ensure_ascii=False)}\n</script>' if jsonld else ''
    return f'''<!doctype html>
<html lang="en-AU">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- PRE-CUTOVER: remove the robots meta tag below at launch (see README "Cutover") -->
<meta name="robots" content="noindex, nofollow">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="TIPT">
<meta property="og:locale" content="en_AU">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/{image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{SITE}/{image}">{extra}
<link rel="icon" type="image/png" href="{p}favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p}css/style-v7.css">
<link rel="stylesheet" href="{p}css/tipt.css">{ld}
</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>
'''

def header(path, active):
    p = '../' * path.count('/')
    items = []
    for href, label in NAV:
        cur = ' class="active" aria-current="page"' if href == active and href == path else (' class="active"' if href == active else '')
        items.append(f'        <li><a href="{p}{href}"{cur}>{label}</a></li>')
    return f'''
<header class="site-header">
  <div class="container header-inner">
    <a href="{p}index.html" class="logo">
      <img src="{p}{I['logo']}" alt="" class="logo-mark" width="40" height="40">
      TIPT
    </a>
    <button class="nav-toggle" aria-expanded="false" aria-controls="primary-nav" aria-label="Toggle navigation menu">
      <span></span><span></span><span></span>
    </button>
    <nav class="primary-nav" id="primary-nav" aria-label="Primary">
      <ul>
{chr(10).join(items)}
      </ul>
    </nav>
  </div>
  <div class="nav-backdrop"></div>
</header>
'''

def newsletter(path):
    p = '../' * path.count('/')
    return f'''
  <section class="block panel newsletter-band" id="newsletter">
    <div class="container newsletter-grid">
      <div>
        <span class="kicker">Newsletter</span>
        <h2>Stay in the loop</h2>
        <p>Get an insight into behind-the-scenes updates on our work, current training, consulting projects and new courses.</p>
      </div>
      <div id="mc_embed_signup">
        <form action="https://tipt.us11.list-manage.com/subscribe/post?u=75c409ced55f7915703501ae9&amp;id=2dacdcd82e" method="post" id="mc-embedded-subscribe-form" name="mc-embedded-subscribe-form" class="mc-form newsletter-form validate" data-success-url="{p}thank-you.html" novalidate>
          <div class="field">
            <label for="mce-FNAME">First name</label>
            <input type="text" name="FNAME" id="mce-FNAME" autocomplete="given-name">
          </div>
          <div class="field">
            <label for="mce-EMAIL">Email <span class="asterisk">*</span></label>
            <input type="email" name="EMAIL" class="required email" id="mce-EMAIL" required autocomplete="email">
          </div>
          <div class="mc-honeypot" aria-hidden="true">
            <input type="text" name="b_75c409ced55f7915703501ae9_2dacdcd82e" tabindex="-1" value="">
          </div>
          <div>
            <button type="submit" name="subscribe" id="mc-embedded-subscribe" class="btn btn-primary">Subscribe</button>
          </div>
          <div id="mce-responses" class="mc-responses">
            <p class="response" id="mce-error-response" hidden></p>
            <p class="response" id="mce-success-response" hidden></p>
          </div>
        </form>
      </div>
    </div>
  </section>
'''

def footer(path, with_newsletter=True):
    p = '../' * path.count('/')
    nl = newsletter(path) if with_newsletter else ''
    mc = f'\n<script src="{p}js/mailchimp-signup-v2.js"></script>' if with_newsletter else ''
    return f'''{nl}
</main>

<footer class="site-footer">
  <div class="container footer-grid">
    <div class="footer-brand">
      <a href="{p}index.html" class="logo">
        <img src="{p}{I['logo']}" alt="" class="logo-mark" width="40" height="40">
        TIPT
      </a>
      <p>Trauma Informed Practice Training. Building psychologically safe, inclusive and resilient workplaces through training, consulting and keynote speaking.</p>
    </div>
    <nav class="footer-nav" aria-label="Footer">
      <h4>Our services</h4>
      <ul>
        <li><a href="{p}training.html#in-person">In-person training courses</a></li>
        <li><a href="{p}training.html#self-paced">Self-paced learning</a></li>
        <li><a href="{p}keynote.html">Keynote speaking</a></li>
        <li><a href="{p}defence.html">Defence</a></li>
        <li><a href="{p}blog.html">Blog</a></li>
      </ul>
    </nav>
    <div class="footer-contact">
      <h4>Contact</h4>
      <p><a href="mailto:tanya@tipt.com.au">tanya@tipt.com.au</a><br><a href="tel:+61424988052">0424 988 052</a><br><a href="https://www.linkedin.com/in/tanya-hallett/" target="_blank" rel="noopener noreferrer">LinkedIn</a></p>
      <p>Open 9am&ndash;5pm Mon&ndash;Fri, other times by appointment.</p>
    </div>
  </div>
  <div class="container footer-acknowledgement">
    <img src="{p}{I['flags']}" alt="Aboriginal, Torres Strait Islander and Progress Pride flags" {wh(I['flags'])} loading="lazy">
    <p>We acknowledge the Whadjuk people of the land on which we primarily operate. We also acknowledge all other Traditional Owners and Custodians of this Country and pay our respects to Elders past and present. We are committed to embracing diversity and eliminating discrimination and stigma through training and education. We welcome people of all identities.</p>
  </div>
  <div class="container footer-bottom">
    <span>&copy; 2026 TIPT &middot; ABN 75 496 991 899</span>
    <span>Trauma Informed Practice Training</span>
  </div>
</footer>

<script src="{p}js/main-v2.js"></script>{mc}
</body>
</html>
'''

def write(path, s):
    full = f'{OUT}/{path}'
    os.makedirs(os.path.dirname(full) or OUT, exist_ok=True)
    open(full, 'w', encoding='utf-8').write(s)

ORG = {
    '@context': 'https://schema.org', '@type': 'ProfessionalService',
    'name': 'TIPT (Trauma Informed Practice Training)', 'alternateName': 'TIPT',
    'url': SITE + '/', 'logo': f'{SITE}/{I["wordmark"]}', 'image': f'{SITE}/{I["team"]}',
    'description': 'Trauma-informed practice training, psychological safety programs, LEGO® SERIOUS PLAY® workshops and keynote speaking for workplaces, government and Defence.',
    'email': 'tanya@tipt.com.au', 'telephone': '+61424988052', 'taxID': '75 496 991 899',
    'areaServed': 'AU', 'address': {'@type': 'PostalAddress', 'addressRegion': 'WA', 'addressCountry': 'AU'},
    'founder': {'@type': 'Person', 'name': 'Tanya Hallett', 'url': 'https://tanyahallett.com'},
    'sameAs': ['https://www.linkedin.com/in/tanya-hallett/', 'https://www.youtube.com/@TIPT-TraumaInformedPract-qe4du', 'https://tanyahallett.com'],
}

def crumbs(*items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + '/' + u} for i, (n, u) in enumerate(items)]}

def testimonial(quote, name, role):
    return f'''        <div class="testimonial-card">
          <p class="testimonial-quote">{quote}</p>
          <div class="testimonial-attribution">
            <strong>{name}</strong>
            {role}
          </div>
        </div>'''

def facade(vid, title, poster, w, h):
    return f'''      <div class="video-embed-wrap">
        <button type="button" class="video-embed video-facade" id="speaker-reel-facade" data-video-id="{vid}" data-video-title="{title}" aria-label="Play: {title}">
          <img src="{poster}" alt="" width="{w}" height="{h}" loading="lazy">
          <span class="video-play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span>
        </button>
      </div>'''

COLORS = ['', ' card-pink', ' card-teal', ' card-orange', ' card-green']
REEL = facade('dZGkqgv3TUQ', 'Tanya Hallett Speaker Reel', 'images/speaker-reel-poster.jpg', *IMG_DIMS['images/speaker-reel-poster.jpg'])

def course_card(c, i, p=''):
    return f'''        <a class="card media-card{COLORS[i % 5]}" href="{p}training/{c["slug"]}.html">
          <img src="{p}{c["image"]}" alt="" {wh(c["image"])} loading="lazy">
          <span class="tag">{E(c["duration"] or "In-person")}</span>
          <h3>{lsp(E(c["title"]))}</h3>
          <p>{E(c["excerpt"])}</p>
          <span class="card-link cta-inline">View course →</span>
        </a>'''

def academy_card(a, i):
    return f'''        <a class="card media-card{COLORS[(i + 2) % 5]}" href="{a["url"]}" target="_blank" rel="noopener noreferrer">
          <img src="{a["image"]}" alt="" {wh(a["image"])} loading="lazy">
          <span class="tag">Self-paced online</span>
          <h3>{E(a["title"])}</h3>
          <p>{E(a["excerpt"])}</p>
          <span class="card-link cta-inline">View on TIPT Academy <span class="visually-hidden">(opens in a new tab)</span>→</span>
        </a>'''

def post_card(b, i, p=''):
    return f'''        <a class="card media-card{COLORS[i % 5]}" href="{p}blog/{b["slug"]}.html">
          <img src="{p}{b["image"]}" alt="" {wh(b["image"])} loading="lazy">
          <span class="tag"><time datetime="{b["date"]}">{fmt_date(b["date"])}</time></span>
          <h3>{E(b["title"])}</h3>
          <p>{E(b["excerpt"])}</p>
          <span class="card-link cta-inline">Read article →</span>
        </a>'''

def fmt_date(d):
    y, m, dd = d.split('-')
    return f'{int(dd)} {["January","February","March","April","May","June","July","August","September","October","November","December"][int(m)-1]} {y}'

# ---------------------------------------------------------------- Home
DESC_HOME = 'Trauma-informed practice training, psychological safety programs and keynote speaking that help Australian workplaces become happier, safer and more inclusive.'
write('index.html', head('index.html', 'TIPT | Trauma Informed Practice Training & Psychological Safety', DESC_HOME, I['team'], jsonld=ORG) + header('index.html', 'index.html') + f'''
<main id="main">

  <section class="hero">
    <div class="container hero-grid">
      <div>
        <span class="hero-eyebrow">Trauma Informed Practice Training</span>
        <h1>Creating a happier and safer workplace</h1>
        <p class="lede">Through our training programs we&rsquo;ll help you actively enhance psychological safety, foster empathy, and create an inclusive workplace.</p>
        <div class="cta-row">
          <a class="btn btn-primary" href="training.html">Explore Training Courses</a>
          <a class="btn btn-secondary" href="contact.html">Get in Touch</a>
        </div>
      </div>
      <img class="hero-photo" src="{I['tanya']}" alt="TIPT founder Tanya Hallett smiling and holding a microphone at a LEGO&reg; SERIOUS PLAY&reg; workshop" {wh(I['tanya'])} fetchpriority="high">
    </div>
  </section>

  <section class="block panel">
    <div class="container split-grid">
      <div>
        <div class="section-head">
          <span class="kicker">How we can help you</span>
          <h2>Training that builds psychosocial safety, not just compliance</h2>
        </div>
        <p>Transform your workplace with our comprehensive Trauma Informed Practice Training, offering half-day, one-day and two-day courses tailored to your specific needs. Delivered by qualified trainers and trauma specialists, our programs empower leaders and employees to actively acquire the knowledge and skills to meet positive duty requirements and provide psychological safety.</p>
        <p>In industries where exposure to workplace trauma or triggering situations is a psychosocial risk, our training increases understanding of trauma and its profound effects on people. Our programs instil insights into the impact of trauma on the mind and body, stress responses, belief systems and behaviours, equipping your team for informed decision-making and more empathetic, effective communication.</p>
        <p>Whether through remote learning or face-to-face sessions, our training creates psychologically safer, more inclusive and empathetic workplaces.</p>
      </div>
      <img class="accred-badge" src="{I['mhfa']}" alt="Mental Health First Aid Australia accredited instructor" {wh(I['mhfa'])} loading="lazy">
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="section-head center">
        <span class="kicker">Watch</span>
        <h2>Psychological safety, brick by brick</h2>
        <p class="lede">What does psychological safety really look like in practice? Watch the speaker reel to see how LEGO&reg; SERIOUS PLAY&reg; unlocks connection, insight and safer ways of working.</p>
      </div>
{REEL}
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="section-head">
        <span class="kicker">Our services</span>
        <h2>Move beyond tick-box compliance</h2>
        <p>We help you build a workplace where people genuinely feel safe and supported. By combining expert training with lived experience, we give your team practical tools to understand trauma&rsquo;s impact, improve communication, and make decisions that prioritise psychological safety. From interactive workshops and self-paced digital courses to keynote talks, we tailor everything to your industry&rsquo;s needs.</p>
      </div>
      <div class="grid grid-2">
        <div class="card">
          <span class="tag">Training</span>
          <h3>In-person training programs</h3>
          <p>From immersive leadership intensives to frontline staff training, our courses provide the practical tools and emotional intelligence needed to drive lasting cultural change.</p>
          <a class="card-link" href="training.html#in-person"><span class="cta-inline">Browse courses →</span></a>
        </div>
        <div class="card card-teal">
          <span class="tag">Online</span>
          <h3>Self-paced learning</h3>
          <p>Our self-paced portal adapts the core principles of our signature courses into a flexible digital format, so your team can learn at a pace that fits, without losing the lived-experience depth that defines our work.</p>
          <a class="card-link" href="training.html#self-paced"><span class="cta-inline">See self-paced courses →</span></a>
        </div>
        <div class="card card-pink">
          <span class="tag">Speaking</span>
          <h3>Keynote speaking</h3>
          <p>Tanya Hallett is a motivational speaker, educator and trauma expert with her own lived experience of PTSD, delivering impactful presentations for leading legal, financial and educational organisations.</p>
          <a class="card-link" href="keynote.html"><span class="cta-inline">Keynote topics →</span></a>
        </div>
        <div class="card card-orange">
          <span class="tag">Defence</span>
          <h3>Defence</h3>
          <p>We partner with Defence organisations to embed trauma-informed practice, psychological safety and cultural intelligence into Defence systems and teams through evidence-based training and consulting.</p>
          <a class="card-link" href="defence.html"><span class="cta-inline">Defence capability →</span></a>
        </div>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="section-head">
        <span class="kicker">From the blog</span>
        <h2>Latest articles</h2>
      </div>
      <div class="grid grid-3">
{chr(10).join(post_card(b, i) for i, b in enumerate(posts[:3]))}
      </div>
      <p class="section-more"><a href="blog.html">All articles →</a></p>
    </div>
  </section>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Ready to discuss your needs?</h2>
        <p>Tell us about your team, your industry and what you&rsquo;re hoping to achieve, and we&rsquo;ll recommend the right program.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="contact.html">Contact Us</a>
        <a class="btn btn-outline-on-dark" href="training.html">View Training Courses</a>
      </div>
    </div>
  </section>
''' + footer('index.html'))

# ---------------------------------------------------------------- About
media_cards = '\n'.join(f'''        <a class="video-card" href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener noreferrer">
          <span class="video-thumb">
            <img src="images/media/yt-{vid}.jpg" alt="" width="480" height="360" loading="lazy">
            <span class="video-play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span>
          </span>
          <span class="video-info">
            <span class="video-source">{src}</span>
            <span class="video-title">{title}</span>
            <span class="video-meta">{meta}</span>
          </span>
        </a>''' for vid, src, title, meta in VIDEOS)
PODS = [(I['pod1'], 'Leading Beyond Limits: Cultivating Creativity with Shawn Carney', 'Leading Beyond Limits: Cultivating Creativity with guest Tanya Hallett', '27 Nov 2024 · 44 min 39 sec'),
        (I['pod2'], 'Triumph Beyond Trauma with Rosie Skene', 'Episode 4 &ndash; Tanya Hallett', '26 Nov 2024 · 1 hr 36 min'),
        (I['pod3'], 'UnhousedUSA: Conversations for the Future with Dr Beth Fisher', 'Tanya Hallett &ndash; Trauma Informed Practices', '23 Nov 2024 · 39 min 38 sec')]
pod_cards = '\n'.join(f'''        <div class="video-card podcast-card">
          <span class="video-thumb square"><img src="{im}" alt="" {wh(im)} loading="lazy"></span>
          <span class="video-info">
            <span class="video-source">Podcast &middot; {src}</span>
            <span class="video-title">{title}</span>
            <span class="video-meta">{meta}</span>
          </span>
        </div>''' for im, src, title, meta in PODS)
write('about.html', head('about.html', 'About Us | TIPT', 'TIPT delivers trauma-informed practice and psychological safety programs, keynotes and consulting for government, Defence and high-risk industries.', I['tanya_stage'], jsonld=crumbs(('Home', ''), ('About Us', 'about.html'))) + header('about.html', 'about.html') + f'''
<main id="main">

  <section class="hero" style="padding-bottom: 2rem;">
    <div class="container">
      <span class="hero-eyebrow">About Us</span>
      <h1>Safer, stronger and more resilient workplaces</h1>
      <p class="lede">Build safer, stronger and more resilient workplaces with our Trauma-Informed Practice and Psychological Safety programs, trusted by leaders across government, Defence and high-risk industries.</p>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="bio-grid">
        <img src="{I['tanya']}" alt="Tanya Hallett holding a microphone at a conference" class="headshot-photo" {wh(I['tanya'])} loading="lazy">
        <div>
          <p class="lede">We deliver high-impact keynote presentations, executive consulting, and tailored training programs with LEGO&reg; SERIOUS PLAY&reg; designed to meet your organisation&rsquo;s unique risk profile, workforce and positive duty obligations.</p>
          <p>Our work goes beyond compliance, equipping leaders and teams with practical capability to embed psychological safety into everyday decision-making, leadership and culture.</p>
          <p>Delivered by a certified LEGO&reg; SERIOUS PLAY&reg; facilitator and trauma specialist, with experience working alongside Defence and complex operating environments, our programs address trauma not as an abstract concept, but as a real psychosocial risk that affects performance, safety, wellbeing and organisational trust.</p>
          <h3>Participants gain a clear, applied understanding of:</h3>
          <ul class="insight-checklist">
            <li>How trauma and chronic stress impact the brain, body, behaviour and belief systems</li>
            <li>Why traditional responses often fail under pressure</li>
            <li>How to respond with confidence, empathy and clarity in high-stakes or triggering situations</li>
            <li>What psychologically safe leadership looks like in practice, not just policy</li>
          </ul>
        </div>
      </div>
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="principle-list narrow">
        <div class="principle">
          <h3>From awareness to action</h3>
          <p>Our approach enables leaders to respond effectively to distress, reduce harm, and foster environments where people feel safe to speak up, perform and recover.</p>
        </div>
        <div class="principle orange">
          <h3>Face-to-face, live online or self-paced</h3>
          <p>Our programs support organisations to move from awareness to action, creating workplaces that are not only compliant, but psychosocially safe, inclusive and resilient by design.</p>
        </div>
        <div class="principle">
          <h3>Where people and performance thrive</h3>
          <p>Build psychologically safe, resilient workplaces, where people and performance thrive.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="section-head">
        <span class="kicker">In the media</span>
        <h2>See TIPT in action</h2>
        <p>As a recognised voice in trauma-informed practice and workplace mental health, we&rsquo;re proud to share our insights through Australia&rsquo;s leading media outlets and industry platforms. Browse recent features and interviews below.</p>
      </div>
      <div class="video-grid">
{media_cards}
{pod_cards}
      </div>
    </div>
  </section>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Bring TIPT to your organisation</h2>
        <p>Keynotes, tailored training and consulting for leaders and teams.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="contact.html">Get in Touch</a>
        <a class="btn btn-outline-on-dark" href="training.html">View Training Courses</a>
      </div>
    </div>
  </section>
''' + footer('about.html'))

# ---------------------------------------------------------------- Keynote
TOPICS = [('resilience-in-japan', 'Resilience in Japan', 'Everything I first learned about resilience, I learned living in Japan.'),
          ('gen-z', 'Gen Z', 'Navigating the new frontier.'),
          ('post-traumatic-growth', 'Post-Traumatic Growth and Empowerment', 'Creating a fulfilling life after trauma.'),
          ('grief-for-dummies', 'Grief for Dummies', '&ldquo;Help! I don&rsquo;t know what to say!&rdquo;'),
          ('trauma-informed-fish-philosophy', 'Trauma-Informed Fish Philosophy', 'Learn how Fish Philosophy and trauma-informed solutions revolutionise an organisation.')]
topic_cards = '\n'.join(f'''        <div class="card{COLORS[i % 5]}" id="{slug}">
          <span class="tag">Keynote</span>
          <h3>{t}</h3>
          <p>{d}</p>
          <a class="card-link" href="contact.html?topic={slug}"><span class="cta-inline">Enquire about this topic →</span></a>
        </div>''' for i, (slug, t, d) in enumerate(TOPICS))
write('keynote.html', head('keynote.html', 'Keynote Speaking with Tanya Hallett | TIPT', 'Book Tanya Hallett, motivational speaker, educator and trauma expert with lived experience of PTSD, for keynotes on resilience, Gen Z, grief and trauma-informed leadership.', I['keynote'],
    jsonld=[crumbs(('Home', ''), ('Keynote', 'keynote.html')), {'@context': 'https://schema.org', '@type': 'Person', 'name': 'Tanya Hallett', 'jobTitle': 'Founder, TIPT; keynote speaker', 'url': 'https://tanyahallett.com', 'image': f'{SITE}/{I["keynote"]}', 'worksFor': {'@type': 'Organization', 'name': 'TIPT', 'url': SITE + '/'}, 'sameAs': ['https://www.linkedin.com/in/tanya-hallett/']}]) + header('keynote.html', 'keynote.html') + f'''
<main id="main">

  <section class="hero">
    <div class="container hero-grid">
      <div>
        <span class="hero-eyebrow">Keynote Speaking</span>
        <h1>Resilience over adversity can make you a powerhouse</h1>
        <p class="lede">Tanya Hallett is a motivational speaker, educator and trauma expert who has her own lived experience of PTSD.</p>
        <p>She works with organisations who want to create teams that are empathetic, innovative, inclusive and resilient, using trauma-informed leadership solutions to enhance organisational productivity and foster positive mental health outcomes for everyone.</p>
        <div class="cta-row">
          <a class="btn btn-primary" href="contact.html">Book Tanya to Speak</a>
          <a class="btn btn-secondary" href="#topics">Speaking Topics</a>
        </div>
      </div>
      <img class="hero-photo" style="object-position: 62% 20%;" src="{I['keynote']}" alt="Tanya Hallett presenting a keynote on stage at Better Boards" {wh(I['keynote'])} fetchpriority="high">
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="bio-grid">
        <img src="{I['profile']}" alt="Portrait of Tanya Hallett" class="headshot-photo" {wh(I['profile'])} loading="lazy">
        <div>
          <span class="kicker">About Tanya</span>
          <p class="lede">Tanya has been a facilitator and trainer for over 20 years, working in Australia and Japan.</p>
          <p>She is the founder of TIPT, a teacher, a Mental Health First Aid Instructor and a certified LEGO&reg; SERIOUS PLAY&reg; Facilitator. She has worked for companies such as Toyota and Mitsubishi and taught at some of the most trauma-affected and hard-to-staff schools in WA. She was awarded the Trailblazer scholarship sponsored by Woodside to complete the Curtin Ignition Program in 2023.</p>
          <p>Behind these achievements, she has overcome intense adversity and has struggled with grief, anxiety, depression and PTSD. She inspires people to see how resilience over adversity can make you a powerhouse.</p>
          <p>She has been a featured speaker on a range of podcasts, both domestically and internationally, and has delivered impactful presentations across a variety of leading legal, financial and educational organisations.</p>
          <p><a href="https://tanyahallett.com" target="_blank" rel="noopener noreferrer" class="external-link">Visit tanyahallett.com {EXT_SVG}</a></p>
        </div>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container split-grid">
      <div>
        <div class="section-head">
          <span class="kicker">The approach</span>
          <h2>Built on the five pillars of trauma-informed practice</h2>
          <p>Tanya&rsquo;s keynotes draw on the five pillars of trauma-informed practice, the importance of accepting things outside of our control, making choices that align with our values, and empowering people to be the best versions of themselves by adopting a resilient mindset.</p>
        </div>
        <h3>Example takeaways include:</h3>
        <ul class="insight-checklist">
          <li>Unlocking the key to innovation and positive mental health</li>
          <li>How the FISH! philosophy transforms</li>
          <li>Kindness matters: people always remember how you made them feel</li>
          <li>Psychological safety isn&rsquo;t mysterious, but it must be consistent</li>
          <li>Why having a sense of humour is crucial in the face of adversity</li>
          <li>Moving to a growth mindset while feeling anxiety</li>
          <li>How to win for yourself when the odds are against you</li>
          <li>Acceptance is king when resistance is futile</li>
          <li>Sow the seeds for resilience and achieve empowerment</li>
        </ul>
      </div>
      <div class="testimonial-card">
        <p class="testimonial-quote">I attended one of Tanya&rsquo;s Trauma-Informed Leadership sessions. The session was informative, authentic, relatable, and informed by Tanya&rsquo;s deep-lived experience and knowledge. Tanya&rsquo;s work is hugely important and I recommend working with her to get ahead of the curve in an area that everyone needs to be across. Tanya is also just so lovely, sparkly, and generous.</p>
        <div class="testimonial-attribution">
          <strong>Dr Kate Raynes-Goldie</strong>
          Chief Connection Officer, The Up Next Company
        </div>
      </div>
    </div>
  </section>

  <section class="block panel" id="topics">
    <div class="container">
      <div class="section-head">
        <span class="kicker">Speaking topics</span>
        <h2>Keynotes people remember</h2>
      </div>
      <div class="grid grid-3">
{topic_cards}
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
{REEL}
    </div>
  </section>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Planning a conference, offsite or leadership event?</h2>
        <p>Get in touch for availability, formats and fees.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="contact.html">Contact Me for More Details</a>
      </div>
    </div>
  </section>
''' + footer('keynote.html'))

# ---------------------------------------------------------------- Defence
D_TESTI = [
    ('Tanya Hallett delivered an outstanding trauma informed seminar for Women in Defence. Her open, compassionate and welcoming delivery style created a safe place for all participants. What sets Tanya apart is her ability to connect with participants and provide them a safe forum to ask questions. Her insights are evidence based, accessible and practical, offering tools and understanding that influence cultural change.', 'Rachel Falzon', 'Founder/National President, Women in Defence Australia'),
    ('Tanya delivered an incredible presentation for our centre. What was most impressive was how open and enthusiastic she is to comments and questions. She was inviting and validating, giving way to vulnerable sharing and nuanced insights which then seamlessly integrated into professional considerations and practice. Thank you for being part of the evolution of this work in Canada&rsquo;s defence team.', 'Rachel Richardson (she/her/elle)', 'Manager, Centre of Expertise in Restorative Services, National Defence | Government of Canada'),
    ('Tanya is a vibrant and engaging presenter who brings energy, warmth, and clarity to every session she leads. She has a remarkable talent for breaking down complex or sensitive topics, creating a learning environment where the team feel understood and encouraged to contribute. Her use of LEGO Serious Play makes learning not only insightful but genuinely fun!', 'Linda Degnan', 'Finance Manager, Redgum Justice'),
    ('Tanya went above and beyond to deliver a hands-on session tailored to the available timeframe that challenged participants while providing an engaging framework for interactive learning. Her bubbly cheerful personality lifted the audience to the point of spontaneous sing-a-long. Thank you Tanya for a wonderfully unique and practical session to explore communication and discover personal strengths.', 'Sheena McKinnon', 'Marketing &amp; Events Manager, Better Boards'),
]
write('defence.html', head('defence.html', 'Defence Training & Consulting | TIPT', 'TIPT partners with Defence organisations to embed trauma-informed practice, psychological safety and cultural intelligence through training and consulting.', I['defence'], jsonld=crumbs(('Home', ''), ('Defence', 'defence.html'))) + header('defence.html', 'defence.html') + f'''
<main id="main">

  <section class="hero">
    <div class="container">
      <span class="hero-eyebrow">Defence</span>
      <h1>Strengthening people, leadership &amp; culture in Defence</h1>
      <p class="lede">TIPT (Trauma-Informed Practice &amp; Training) partners with Defence organisations to enhance capability, wellbeing and leadership effectiveness.</p>
      <p>We deliver evidence-based training and consulting designed to embed trauma-informed practice, psychological safety and cultural intelligence into Defence systems and teams.</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="contact.html">Partner with TIPT</a>
        <a class="btn btn-secondary" href="downloads/tipt-brochure-2025-11.pdf">Download the Brochure</a>
      </div>
    </div>
  </section>

  <section class="block panel">
    <div class="container split-grid">
      <figure class="differentiator-figure figure-compact">
        <img src="{I['defence']}" alt="Tanya Hallett holding TIPT&rsquo;s award at the Fortify the Future Defence industry event, 2025" {wh(I['defence'])} loading="lazy">
      </figure>
      <div>
        <span class="kicker">Award</span>
        <h2>Recognised for leadership in Diversity, Equity &amp; Inclusion</h2>
        <p>In 2025, TIPT was awarded for outstanding leadership in Diversity, Equity and Inclusion across the Defence and Defence Industry sectors in Western Australia.</p>
        <p>This award underscores TIPT&rsquo;s ongoing contribution to fostering inclusive cultures, advancing workforce wellbeing, and strengthening Defence capability through trauma-informed practice.</p>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="grid grid-2">
        <div class="card">
          <span class="tag">Training</span>
          <h2>Practical. Interactive. Impactful.</h2>
          <p>Our training programs are designed to develop confident leaders, resilient teams and psychologically safe workplaces across Defence. Sessions are delivered using the LEGO&reg; SERIOUS PLAY&reg; methodology, ensuring engagement, reflection and real-world application.</p>
          <h3>Programs include:</h3>
          <ul class="insight-checklist">
            <li>Trauma-Informed Leadership</li>
            <li>Managing Burnout &amp; Vicarious Trauma</li>
            <li>Psychological Safety in Teams</li>
            <li>Trauma-Informed Sexual Harassment &amp; Assault Response</li>
            <li>Trauma-Informed Investigations &amp; Complaint Handling</li>
            <li>Managing and Responding to PTSD</li>
            <li>Strategic Planning &amp; Team Building</li>
            <li>Cultural Inclusivity</li>
            <li>Leading and Engaging Gen Z</li>
            <li>Mental Health First Aid</li>
          </ul>
          <p>Our training turns insight into action, building capability that lasts.</p>
        </div>
        <div class="card card-teal">
          <span class="tag">Consulting</span>
          <h2>Systems that prioritise wellbeing</h2>
          <p>TIPT provides strategic consulting services to help Defence organisations design and implement systems that prioritise wellbeing, inclusion and performance.</p>
          <h3>Our expertise includes:</h3>
          <ul class="insight-checklist">
            <li>Trauma-Informed Policy &amp; Process Design</li>
            <li>Organisational Culture &amp; Integration Strategies</li>
            <li>Education &amp; Workforce Development Advisory</li>
            <li>Defence Family &amp; Community Integration Support</li>
          </ul>
          <p>We partner with Defence to strengthen culture, enhance readiness and align wellbeing with strategic outcomes.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="section-head center">
        <span class="kicker">Watch</span>
        <h2>TIPT at Indo Pacific 2025</h2>
      </div>
      <div class="video-embed-wrap">
        <button type="button" class="video-embed video-facade" data-video-id="NHPqAslmetY" data-video-title="Expo vignette: TIPT @ Indo Pacific 2025" aria-label="Play: Expo vignette, TIPT at Indo Pacific 2025">
          <img src="images/media/yt-NHPqAslmetY.jpg" alt="" width="480" height="360" loading="lazy">
          <span class="video-play" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span>
        </button>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="section-head">
        <span class="kicker">Testimonials</span>
        <h2>What partners say</h2>
      </div>
      <div class="grid grid-2">
{chr(10).join(testimonial(*t) for t in D_TESTI)}
      </div>
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="grid grid-2">
        <div class="card card-orange">
          <span class="tag">PDF</span>
          <h3>TIPT Quad Chart</h3>
          <p>Download your own copy now.</p>
          <a class="btn btn-primary" href="downloads/tipt-quad-chart-2025-06.pdf">Download Quad Chart</a>
        </div>
        <div class="card card-pink">
          <span class="tag">PDF</span>
          <h3>TIPT Brochure</h3>
          <p>Download your own copy now.</p>
          <a class="btn btn-primary" href="downloads/tipt-brochure-2025-11.pdf">Download Brochure</a>
        </div>
      </div>
    </div>
  </section>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Partner with TIPT</h2>
        <p>TIPT is a trusted provider of Defence training and consulting, specialising in trauma-informed practice, leadership development and organisational culture. Contact us to discuss how we can support your organisation&rsquo;s people, culture and capability goals.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="contact.html">Contact Us</a>
      </div>
    </div>
  </section>
''' + footer('defence.html'))

# ---------------------------------------------------------------- Training (listing)
write('training.html', head('training.html', 'Training Courses: In-Person & Self-Paced | TIPT', 'Trauma-informed training courses for Australian workplaces: in-person and live-online workshops, LEGO® SERIOUS PLAY® sessions and self-paced online learning.', courses[0]['image'],
    jsonld=[crumbs(('Home', ''), ('Training Courses', 'training.html')), {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'url': f'{SITE}/training/{c["slug"]}.html', 'name': c['title']} for i, c in enumerate(courses)]}]) + header('training.html', 'training.html') + f'''
<main id="main">

  <section class="hero" style="padding-bottom: 2rem;">
    <div class="container">
      <span class="hero-eyebrow">Training Courses</span>
      <h1>Training that drives lasting cultural change</h1>
      <p class="lede">From immersive leadership intensives to frontline staff training and flexible online learning, our courses provide the practical tools and emotional intelligence your people need.</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="#in-person">In-Person Courses</a>
        <a class="btn btn-secondary" href="#self-paced">Self-Paced Learning</a>
      </div>
    </div>
  </section>

  <section class="block panel anchor-offset" id="in-person">
    <div class="container">
      <div class="section-head">
        <span class="kicker">In-person &amp; live online</span>
        <h2>In-person training courses</h2>
        <p>Our courses offer a dedicated space for teams to step away from the daily grind and engage in deep, facilitated discussions on psychosocial safety and trauma-informed practice. By bringing our experts directly into your environment, we create a high-impact learning experience that fosters immediate trust, encourages vulnerability, and allows real-time tailoring to your organisation&rsquo;s unique challenges.</p>
        <p>Courses may be delivered in a classroom environment or online.</p>
      </div>
      <div class="grid grid-3">
{chr(10).join(course_card(c, i) for i, c in enumerate(courses))}
      </div>
    </div>
  </section>

  <section class="block anchor-offset" id="self-paced">
    <div class="container">
      <div class="split-grid">
        <div class="section-head">
          <span class="kicker">TIPT Academy</span>
          <h2>Self-paced learning courses</h2>
          <p>You already know the impact of TIPT&rsquo;s trauma-informed approach; now those essential insights are available exactly when you need them. Our self-paced portal takes the core principles of our signature courses and adapts them into a flexible, digital format.</p>
          <p>This allows you and your team to dive deep into psychosocial safety and leadership at a pace that fits your schedule, without losing the lived-experience depth that defines our work.</p>
        </div>
        <img class="rounded-photo" src="{I['selfpaced']}" alt="" {wh(I['selfpaced'])} loading="lazy">
      </div>
      <div class="grid grid-3">
{chr(10).join(academy_card(a, i) for i, a in enumerate(academy))}
      </div>
    </div>
  </section>

  <section class="block panel anchor-offset" id="work-with-us">
    <div class="container">
      <div class="section-head">
        <span class="kicker">How to work with us</span>
        <h2>Training built around your organisation</h2>
      </div>
      <div class="grid grid-2">
        <div class="card">
          <h3>For Human Resources teams</h3>
          <p>Customised training can be provided to your HR team to tackle specific issues related to trauma-informed practice, Mental Health First Aid, and identifying and mitigating psychosocial hazards. Training can be tailored to the context of your industry when providing support to individual employees and teams.</p>
        </div>
        <div class="card card-pink">
          <h3>For managers and leaders</h3>
          <p>Managers and leaders may prefer sessions delivered separately from their team, tailored to their work context. With the changing laws regarding positive duty and psychosocial hazards, managers and leaders now more than ever need a solid understanding of trauma-informed practice and mental health to ensure the safety of themselves and their employees.</p>
        </div>
        <div class="card card-teal">
          <h3>Customised training programs</h3>
          <p>TIPT can create and run customised training programs to address specific challenges your organisation may be facing. Whether you need a variation on programs offered or an entirely bespoke program, we can help.</p>
        </div>
        <div class="card card-orange">
          <h3>Group training</h3>
          <p>If your team or organisation needs several people to complete the same training, get it all done at once. We can come to your premises and run the training face to face, or set it up online.</p>
        </div>
        <div class="card card-green">
          <h3>Larger audiences</h3>
          <p>If you need to reach many attendees quickly, a presentation may be the way to do it. An overview of our courses can be given in a presentation format to fit a specific timeframe or requirement.</p>
        </div>
        <div class="card">
          <h3>Listening and planning sessions: return to work</h3>
          <p>If an employee has suffered a psychological injury due to an incident or trauma, returning to the workplace can feel distressing and overwhelming. Founder Tanya Hallett can provide an impartial, safe space for the employee to be listened to and validated, before creating an individual return-to-work or support plan that addresses their psychological safety.</p>
        </div>
      </div>
      <div class="lived-experience">
        <h3>Lived experience</h3>
        <p>Many people find they relate more to a presenter with lived experience. <a href="keynote.html">TIPT founder Tanya Hallett</a> has extensive lived experience of trauma, including PTSD, anxiety and depression, grief and domestic violence. Get in touch if you have a team that would benefit from hearing personal stories of resilience and recovery.</p>
      </div>
    </div>
  </section>

  <section class="block">
    <div class="container">
      <div class="grid grid-2">
        <div>
          <h2>Training delivery options</h2>
          <ul class="format-meta delivery-list">
            <li><span>Client premises</span><span>Private training for your team on your own premises, in Perth and throughout WA.</span></li>
            <li><span>Zoom training</span><span>Remote training for staff spread across locations or working from home.</span></li>
            <li><span>Public training</span><span>Individuals can join scheduled public courses. <a href="contact.html">Ask about upcoming dates</a>.</span></li>
          </ul>
        </div>
        <div>
          <h2>Prerequisites &amp; terms</h2>
          <ul>
            <li>For training on client premises, the room will need a whiteboard and projector.</li>
            <li>A 20% deposit is required when booking training for a group, with the balance paid 24 hours before the training.</li>
            <li>Course fees cannot be refunded, but training can be rescheduled within a 12-month period.</li>
            <li>If cancellation is given less than 24 hours in advance, rescheduling will not be possible.</li>
            <li>Clients who require customised training will need to meet with us beforehand to discuss specific requirements.</li>
          </ul>
        </div>
      </div>
    </div>
  </section>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Ready to discuss your needs?</h2>
        <p>We can run a dedicated course for your team at a venue of your choosing.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="contact.html">Contact Us</a>
      </div>
    </div>
  </section>
''' + footer('training.html'))

# ---------------------------------------------------------------- Course detail pages
for i, c in enumerate(courses):
    path = f'training/{c["slug"]}.html'
    others = [courses[(i + k) % len(courses)] for k in (1, 2, 3)]
    ld = [crumbs(('Home', ''), ('Training Courses', 'training.html'), (c['title'], path)),
          {'@context': 'https://schema.org', '@type': 'Course', 'name': c['title'], 'description': c['desc'], 'url': f'{SITE}/{path}',
           'image': f'{SITE}/{c["image"]}', 'provider': {'@type': 'Organization', 'name': 'TIPT', 'sameAs': SITE + '/'},
           **({'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': ['Onsite', 'Online']}} if 'online' in c['delivery'].lower() else {})}]
    suitable = f'''
        <h2>This course is suitable for</h2>
        <p>{E(c["suitable"])}</p>''' if c['suitable'] else ''
    outcomes = f'''
        <h2>After this course you will be able to</h2>
{c["outcomes"]}''' if c['outcomes'] else ''
    write(path, head(path, f'{c["title"]} | Training Course | TIPT', c['desc'], c['image'], jsonld=ld) + header(path, 'training.html') + f'''
<main id="main">

  <section class="hero" style="padding-bottom: 2rem;">
    <div class="container">
      <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="../training.html">Training Courses</a> <span aria-hidden="true">/</span> <span aria-current="page">{lsp(E(c["title"]))}</span></nav>
      <span class="hero-eyebrow">Training course</span>
      <h1>{lsp(E(c["title"]))}</h1>
    </div>
  </section>

  <section class="block" style="padding-top: 0;">
    <div class="container course-grid">
      <article class="prose">
        <h2>Course description</h2>
{lsp(c["body"]).replace("<sup><sup>®</sup></sup>", "<sup>®</sup>")}{suitable}{outcomes}
      </article>
      <aside class="course-aside">
        <img class="rounded-photo" src="../{c["image"]}" alt="" {wh(c["image"])}>
        <div class="card">
          <ul class="format-meta">
            <li><span>Course duration</span><span>{E(c["duration"])}</span></li>
{f'            <li><span>Delivery options</span><span>{E(c["delivery"])}</span></li>{chr(10)}' if c["delivery"] else ''}          </ul>
          <h3>Need this course for your team?</h3>
          <p>We can run a dedicated course for your team at a venue of your choosing.</p>
          <a class="btn btn-primary" href="../contact.html?topic={c["slug"]}">Enquire About This Course</a>
          <p class="aside-link"><a href="../training.html#work-with-us">How we work with organisations →</a></p>
        </div>
      </aside>
    </div>
  </section>

  <section class="block panel">
    <div class="container">
      <div class="section-head">
        <span class="kicker">More courses</span>
        <h2>You might also be interested in</h2>
      </div>
      <div class="grid grid-3">
{chr(10).join(course_card(o, k, '../') for k, o in enumerate(others))}
      </div>
      <p class="section-more"><a href="../training.html">All training courses →</a></p>
    </div>
  </section>
''' + footer(path))

# ---------------------------------------------------------------- Blog index + posts
write('blog.html', head('blog.html', 'Blog | TIPT', 'Articles on trauma-informed practice, psychological safety, workplace bullying, PTSD and leadership from TIPT founder Tanya Hallett.', posts[0]['image'],
    jsonld=[crumbs(('Home', ''), ('Blog', 'blog.html')), {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'TIPT Blog', 'url': f'{SITE}/blog.html',
        'blogPost': [{'@type': 'BlogPosting', 'headline': b['title'], 'url': f'{SITE}/blog/{b["slug"]}.html', 'datePublished': b['date']} for b in posts]}]) + header('blog.html', 'blog.html') + f'''
<main id="main">

  <section class="hero" style="padding-bottom: 2rem;">
    <div class="container">
      <span class="hero-eyebrow">Blog</span>
      <h1>Our blog</h1>
      <p class="lede">A candid exploration of the personal and professional experiences that shape today&rsquo;s society and workplaces.</p>
      <p>By bridging the gap between lived experience and professional practice, these articles dissect prevalent industry issues and offer practical wisdom and evidence-based perspectives to help build safer workplaces.</p>
    </div>
  </section>

  <section class="block" style="padding-top: 1rem;">
    <div class="container">
      <div class="grid grid-3">
{chr(10).join(post_card(b, i) for i, b in enumerate(posts))}
      </div>
    </div>
  </section>
''' + footer('blog.html'))

for i, b in enumerate(posts):
    path = f'blog/{b["slug"]}.html'
    newer = posts[i - 1] if i > 0 else None
    older = posts[i + 1] if i + 1 < len(posts) else None
    pn = []
    if older: pn.append(f'<a class="post-nav-prev" href="{older["slug"]}.html"><span>Previous article</span>{E(older["title"])}</a>')
    if newer: pn.append(f'<a class="post-nav-next" href="{newer["slug"]}.html"><span>Next article</span>{E(newer["title"])}</a>')
    ld = [crumbs(('Home', ''), ('Blog', 'blog.html'), (b['title'], path)),
          {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': b['title'], 'description': b['desc'],
           'image': f'{SITE}/{b["image"]}', 'datePublished': b['date'], 'dateModified': b['modified'],
           'author': {'@type': 'Person', 'name': 'Tanya Hallett', 'url': 'https://tanyahallett.com'},
           'publisher': {'@type': 'Organization', 'name': 'TIPT', 'logo': {'@type': 'ImageObject', 'url': f'{SITE}/{I["wordmark"]}'}},
           'mainEntityOfPage': f'{SITE}/{path}'}]
    extra = f'\n<meta property="article:published_time" content="{b["date"]}">\n<meta property="article:modified_time" content="{b["modified"]}">\n<meta property="article:author" content="Tanya Hallett">'
    write(path, head(path, f'{b["title"]} | TIPT Blog', b['desc'], b['image'], og_type='article', jsonld=ld, extra=extra) + header(path, 'blog.html') + f'''
<main id="main">

  <article>
    <section class="hero post-hero">
      <div class="container narrow">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="../blog.html">Blog</a></nav>
        <h1>{E(b["title"])}</h1>
        <p class="post-meta">By Tanya Hallett &middot; <time datetime="{b["date"]}">{fmt_date(b["date"])}</time></p>
      </div>
    </section>

    <div class="container narrow">
      <img class="post-image" src="../{b["image"]}" alt="" {wh(b["image"])} fetchpriority="high">
      <div class="prose">
{b["body"]}
      </div>
      <nav class="post-nav" aria-label="More articles">
        {chr(10).join("        " + x if k else x for k, x in enumerate(pn)).strip()}
      </nav>
    </div>
  </article>

  <section class="block dark cta-band">
    <div class="container">
      <div class="section-head center">
        <h2>Bring trauma-informed practice to your workplace</h2>
        <p>Training, keynotes and consulting that build psychological safety.</p>
      </div>
      <div class="cta-row">
        <a class="btn btn-on-dark" href="../training.html">View Training Courses</a>
        <a class="btn btn-outline-on-dark" href="../contact.html">Contact Us</a>
      </div>
    </div>
  </section>
''' + footer(path))

# ---------------------------------------------------------------- Contact
topic_opts = '\n'.join(f'              <option value="{c["slug"]}">{E(c["title"])}</option>' for c in courses)
write('contact.html', head('contact.html', 'Contact Us | TIPT', 'Contact TIPT about trauma-informed training, keynote speaking, Defence programs or consulting. Call Tanya Hallett on 0424 988 052 or email tanya@tipt.com.au.', I['tanya_stage'],
    jsonld=[crumbs(('Home', ''), ('Contact', 'contact.html')), dict(ORG, **{'@type': 'ProfessionalService', 'contactPoint': {'@type': 'ContactPoint', 'telephone': '+61424988052', 'email': 'tanya@tipt.com.au', 'contactType': 'customer service', 'areaServed': 'AU', 'availableLanguage': 'English', 'hoursAvailable': {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': '09:00', 'closes': '17:00'}}})]) + header('contact.html', 'contact.html') + f'''
<main id="main">

  <section class="hero" style="padding-bottom: 1rem;">
    <div class="container">
      <span class="hero-eyebrow">Contact</span>
      <h1>Get in touch</h1>
      <p class="lede">For training, keynote, Defence or consulting enquiries, use the form below or contact Tanya directly.</p>
    </div>
  </section>

  <section class="block" style="padding-top: 1rem;">
    <div class="container contact-grid">

      <div>
        <h2>Send a message</h2>
        <p class="topic-note" id="topic-note" hidden>Enquiring about <strong id="topic-note-name"></strong>. <a href="contact.html">Not the right topic? Clear it</a>.</p>
        <form class="contact-form" action="https://formspree.io/f/maewnrov" method="POST" novalidate>
          <input type="hidden" id="topic-field" name="topic" value="">
          <div class="field">
            <label for="name">Name</label>
            <input type="text" id="name" name="name" autocomplete="name" required>
          </div>
          <div class="field">
            <label for="email">Email</label>
            <input type="email" id="email" name="email" autocomplete="email" required>
          </div>
          <div class="field">
            <label for="phone">Phone <span class="optional">(optional)</span></label>
            <input type="tel" id="phone" name="phone" autocomplete="tel">
          </div>
          <div class="field">
            <label for="organisation">Organisation <span class="optional">(optional)</span></label>
            <input type="text" id="organisation" name="organisation" autocomplete="organization">
          </div>
          <div class="field">
            <label for="message">Message</label>
            <textarea id="message" name="message" required placeholder="Tell us about your team, the training or event you have in mind, and any dates."></textarea>
          </div>
          <input type="text" name="_gotcha" style="display:none" tabindex="-1" autocomplete="off">
          <input type="hidden" name="_subject" value="New enquiry from tipt.com.au">
          <div>
            <button type="submit" class="btn btn-primary">Send Message</button>
          </div>
          <p class="form-note" role="status" hidden>Thanks! Your message has been sent. We&rsquo;ll get back to you very soon.</p>
          <p class="form-note form-error" role="status" hidden>Sorry, something went wrong sending your message. Please try again or email <a href="mailto:tanya@tipt.com.au">tanya@tipt.com.au</a> directly.</p>
        </form>
      </div>

      <div>
        <h2>Contact us directly</h2>
        <p>We&rsquo;re open 9am&ndash;5pm Monday to Friday, and at other times by appointment.</p>
        <div class="direct-contact">
          <p style="margin-bottom: 0.3em;">Call Tanya direct on <a href="tel:+61424988052">0424 988 052</a></p>
          <p style="margin-bottom: 0.3em;">Email <a href="mailto:tanya@tipt.com.au">tanya@tipt.com.au</a></p>
          <p><a href="https://www.linkedin.com/in/tanya-hallett/" target="_blank" rel="noopener noreferrer" class="external-link">Follow us on LinkedIn
            {EXT_SVG}
          </a></p>
        </div>
        <div class="direct-contact">
          <h4 style="font-family: var(--font-display); margin-bottom: 0.5em;">Booking a keynote?</h4>
          <p>See Tanya&rsquo;s <a href="keynote.html">speaking topics</a> or visit
            <a href="https://tanyahallett.com" target="_blank" rel="noopener noreferrer" class="external-link">tanyahallett.com
              {EXT_SVG}
            </a>.
          </p>
        </div>
      </div>

    </div>
  </section>
''' + footer('contact.html'))

# ---------------------------------------------------------------- Thank you (newsletter)
write('thank-you.html', head('thank-you.html', "You're subscribed | TIPT", 'Thanks for subscribing to the TIPT newsletter.', I['team']) + header('thank-you.html', '') + f'''
<main id="main">

  <section class="hero">
    <div class="container">
      <div class="card thankyou-card">
        <span class="tag">Newsletter</span>
        <h1>Thanks for subscribing</h1>
        <p>You&rsquo;re on the list. Look out for behind-the-scenes updates on our work, current training, consulting projects and new courses.</p>
        <a class="btn btn-primary" href="training.html">Explore Training Courses</a>
      </div>
      <p class="thankyou-back"><a href="index.html">&larr; Back to home</a></p>
    </div>
  </section>
''' + footer('thank-you.html', with_newsletter=False))

# ---------------------------------------------------------------- 404
# GitHub Pages serves 404.html at whatever path was requested, so every local URL must be root-absolute.
def root_abs(s):
    return re.sub(r'(href|src)="(?!https?:|#|mailto:|tel:|/)([^"]+)"', r'\1="/\2"', s)

write('404.html', root_abs(head('404.html', 'Page not found | TIPT', 'The page you were looking for could not be found.', I['team']) + header('404.html', '') + f'''
<main id="main">

  <section class="hero">
    <div class="container">
      <span class="hero-eyebrow">404</span>
      <h1>We couldn&rsquo;t find that page</h1>
      <p class="lede">Our website has moved to a new home and some addresses have changed. Try one of these instead:</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="index.html">Home</a>
        <a class="btn btn-secondary" href="training.html">Training Courses</a>
        <a class="btn btn-secondary" href="blog.html">Blog</a>
        <a class="btn btn-secondary" href="contact.html">Contact</a>
      </div>
    </div>
  </section>
''' + footer('404.html', with_newsletter=False)))

# ---------------------------------------------------------------- redirects
R = [('/', '/'), ('/about/', '/about.html'), ('/keynote-speaking/', '/keynote.html'), ('/defence/', '/defence.html'),
     ('/services/', '/training.html#work-with-us'), ('/contact/', '/contact.html'), ('/thank-you/', '/contact.html'),
     ('/privacy-policy/', '/'), ('/blogs/', '/blog.html'), ('/courses/', '/training.html'), ('/academy/', '/training.html#self-paced')]
R += [(f'/blogs/{b["slug"]}/', f'/blog/{b["slug"]}.html') for b in posts]
R += [(f'/courses/{c["slug"]}/', f'/training/{c["slug"]}.html') for c in courses]
R += [(f'/academy/{a["slug"]}/', '/training.html#self-paced') for a in academy]
STUBS = [r for r in R if r[0] != '/']
EXTRA = [('/wp-content/uploads/2025/10/TIPT-Brochure-202511.pdf', '/downloads/tipt-brochure-2025-11.pdf'),
         ('/wp-content/uploads/2025/10/TIPT-Quad-Chart-June2025.pdf', '/downloads/tipt-quad-chart-2025-06.pdf'),
         ('/wp-content/uploads/2024/04/TIPT-Brochure-20240405.pdf', '/downloads/tipt-brochure-2024-04.pdf'),
         ('/feed/', '/blog.html'), ('/blogs/feed/', '/blog.html'), ('/comments/feed/', '/'),
         ('/sitemap_index.xml', '/sitemap.xml'), ('/page-sitemap.xml', '/sitemap.xml'), ('/blogs-sitemap.xml', '/sitemap.xml'),
         ('/courses-sitemap.xml', '/sitemap.xml'), ('/wp-sitemap.xml', '/sitemap.xml')]
with open(f'{OUT}/redirects.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['source_url', 'target_url', 'status_code', 'notes'])
    for s, t in R[1:] + EXTRA:
        note = {'/privacy-policy/': 'old page was an empty "Terms and Conditions" stub', '/thank-you/': 'old contact-form confirmation page'}.get(s, '')
        if s.startswith('/academy/') and s != '/academy/': note = 'self-paced course; enrolment lives on tipt.learnworlds.com'
        w.writerow([SITE + s, SITE + t, 301, note])

for s, t in STUBS:
    depth = s.strip('/').count('/') + 1
    rel = '../' * depth + t.lstrip('/')
    write(s.strip('/') + '/index.html', f'''<!doctype html>
<html lang="en-AU">
<head>
<meta charset="UTF-8">
<!-- Redirect stub for the old WordPress URL {s} (see redirects.csv). -->
<meta name="robots" content="noindex">
<title>Moved</title>
<link rel="canonical" href="{SITE}{t}">
<meta http-equiv="refresh" content="0; url={rel}">
<script>location.replace({json.dumps(rel)});</script>
</head>
<body>
<p>This page has moved to <a href="{rel}">{SITE}{t}</a>.</p>
</body>
</html>
''')

# ---------------------------------------------------------------- sitemap / robots
SM = [('', '1.0', 'monthly', TODAY), ('about.html', '0.8', 'monthly', TODAY), ('keynote.html', '0.8', 'monthly', TODAY),
      ('defence.html', '0.8', 'monthly', TODAY), ('training.html', '0.9', 'monthly', TODAY), ('blog.html', '0.7', 'weekly', TODAY),
      ('contact.html', '0.8', 'yearly', TODAY)]
SM += [(f'training/{c["slug"]}.html', '0.7', 'monthly', TODAY) for c in courses]
SM += [(f'blog/{b["slug"]}.html', '0.6', 'yearly', b['modified']) for b in posts]
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
    f'  <url>\n    <loc>{SITE}/{u}</loc>\n    <lastmod>{d}</lastmod>\n    <changefreq>{cf}</changefreq>\n    <priority>{p}</priority>\n  </url>\n' for u, p, cf, d in SM) + '</urlset>\n')
write('robots.txt', '''# PRE-CUTOVER: block all crawling until tipt.com.au points at this site.
# At cutover, replace this whole file with the "LIVE" block below (see README).
User-agent: *
Disallow: /

# LIVE (uncomment at cutover, delete the two lines above):
# User-agent: *
# Allow: /
# Disallow: /thank-you.html
#
# Sitemap: https://tipt.com.au/sitemap.xml
''')

json.dump({'posts': [(b['slug'], b['old']) for b in posts], 'courses': [(c['slug'], c['duration'], c['delivery'], bool(c['outcomes']), bool(c['suitable'])) for c in courses]}, sys.stdout, indent=1)

# ---------------------------------------------------------------- contact-form topic labels (?topic=slug)
labels = {c['slug']: c['title'] for c in courses}
labels.update({slug: html.unescape(re.sub('<[^>]+>', '', t)) + ' (keynote)' for slug, t, _ in TOPICS})
js = open(f'{OUT}/js/main-v2.js').read()
body = ',\n'.join(f"      '{k}': {json.dumps(v, ensure_ascii=False)}" for k, v in labels.items())
js = re.sub(r"var TOPIC_LABELS = [^;]*;", "var TOPIC_LABELS = {\n" + body.replace('\\', '\\\\') + "\n    };", js, count=1)
open(f'{OUT}/js/main-v2.js', 'w').write(js)
