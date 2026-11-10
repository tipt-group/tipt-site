"""Extract readable content (headings, paras, lists, links, images) from Divi WP pages."""
import sys, os, re, json
from html.parser import HTMLParser
from html import unescape

SKIP = {'script','style','noscript','svg','header','footer','nav','form','iframe'}
BLOCK = {'p','h1','h2','h3','h4','h5','h6','li','blockquote','figcaption','td','th','div','section','br'}

class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.out=[]; s.buf=''; s.skip=0; s.stack=[]; s.imgs=[]; s.links=[]; s.inmain=False; s.depth=0
        s.meta={}; s.title=''; s.intitle=False; s.cur=None; s.href=None
    def flush(s):
        t=re.sub(r'\s+',' ',s.buf).strip()
        if t and s.inmain: s.out.append((s.cur or 'p')+': '+t)
        s.buf=''
    def handle_starttag(s,tag,a):
        a=dict(a)
        if tag=='title': s.intitle=True
        if tag=='meta':
            k=a.get('name') or a.get('property')
            if k: s.meta[k]=a.get('content','')
        cls=a.get('class','') or ''
        if a.get('id') in ('main-content','et-main-area') : s.inmain=True
        if tag in SKIP and s.inmain: s.skip+=1
        if s.skip: return
        if tag in BLOCK: s.flush(); s.cur=tag if tag!='div' else s.cur
        if tag in ('h1','h2','h3','h4','h5','h6','li','p','blockquote'): s.cur=tag
        if tag=='a' and s.inmain:
            s.href=a.get('href'); s.buf+=' ['
        if tag=='img' and s.inmain:
            src=a.get('data-src') or a.get('src') or ''
            s.imgs.append((src,a.get('alt',''))); s.out.append(f'img: {src} | alt={a.get("alt","")}')
        if s.inmain and 'background-image' in (a.get('style') or ''):
            for m in re.findall(r'url\(([^)]+)\)',a['style']): s.out.append('bgimg: '+m.strip('\'"'))
        if tag=='source' and s.inmain and a.get('src'): s.out.append('video: '+a['src'])
    def handle_endtag(s,tag):
        if tag=='title': s.intitle=False
        if tag in SKIP and s.skip: s.skip-=1; return
        if s.skip: return
        if tag=='a' and s.inmain and s.href is not None:
            s.buf+=f']({s.href})'; s.links.append(s.href); s.href=None
        if tag in BLOCK: s.flush(); s.cur=None
    def handle_data(s,d):
        if s.intitle: s.title+=d
        if s.skip: return
        s.buf+=d

html=open(sys.argv[1],encoding='utf-8',errors='replace').read()
# capture iframes (youtube/vimeo/forms) and background images from inline <style> too
p=P(); p.feed(html); p.flush()
print('TITLE:',p.title.strip())
for k in ('description','og:description','og:image','article:published_time'):
    if k in p.meta: print(k.upper()+':',p.meta[k])
for m in re.findall(r'<iframe[^>]+src="([^"]+)"',html): print('IFRAME:',m)
print('---')
prev=None
for l in p.out:
    l=re.sub(r'\[\s*\]\([^)]*\)','',l)
    if l!=prev and l.split(': ',1)[-1].strip(): print(l)
    prev=l
