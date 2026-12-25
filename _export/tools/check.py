import os, re, sys
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote
ROOT = sys.argv[1]
VOID = {'meta','link','img','br','input','hr','source','area','col','embed','wbr','track','base','param'}
bad = 0; ids = {}
class P(HTMLParser):
    def __init__(s): super().__init__(); s.stack=[]; s.err=[]; s.refs=[]; s.ids=set()
    def handle_starttag(s,t,a):
        a=dict(a)
        if 'id' in a: s.ids.add(a['id'])
        for k in ('href','src'):
            if a.get(k): s.refs.append(a[k])
        if t not in VOID: s.stack.append((t,s.getpos()))
    def handle_endtag(s,t):
        if t in VOID: return
        if not s.stack or s.stack[-1][0]!=t:
            s.err.append(f'unexpected </{t}> at {s.getpos()} (open: {s.stack[-1] if s.stack else None})')
            for i in range(len(s.stack)-1,-1,-1):
                if s.stack[i][0]==t: del s.stack[i:]; break
        else: s.stack.pop()
pages = {}
for dp, _, fs in os.walk(ROOT):
    if '/.git' in dp or '/_export' in dp or '/_includes' in dp or '/_layouts' in dp or '/.gem' in dp or '/_site' in dp: continue
    for f in fs:
        if f.endswith('.html'):
            p = os.path.join(dp, f); x = P(); x.feed(open(p).read()); pages[p] = x
            for e in x.err + [f'unclosed {s}' for s in x.stack]: print('PARSE', p, e); bad += 1
for p, x in pages.items():
    for r in x.refs:
        u = urlparse(r)
        if u.scheme or r.startswith(('mailto:', 'tel:')): continue
        if r.startswith('/'): tgt = os.path.join(ROOT, u.path.lstrip('/'))
        else: tgt = os.path.normpath(os.path.join(os.path.dirname(p), unquote(u.path))) if u.path else p
        if os.path.isdir(tgt): tgt = os.path.join(tgt, 'index.html')
        if not os.path.exists(tgt): print('BROKEN', p, r); bad += 1; continue
        if u.fragment and tgt in pages and u.fragment not in pages[tgt].ids: print('ANCHOR', p, r); bad += 1
print(len(pages), 'pages checked,', bad, 'problems')
