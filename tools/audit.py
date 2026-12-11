import re,glob,os,json,collections,sys
SITE="https://www.igamingdeveloper.com"
pages={}
for f in glob.glob('**/index.html',recursive=True):
    if f.startswith(('dist','node_modules','buildtools','content-drafts','tools')): continue
    path='/'+f[:-10].replace('\\','/'); path=path if path!='/' else '/'
    pages[path]=open(f,encoding='utf-8').read()
def g(rx,s,fl=re.S):
    m=re.search(rx,s,fl); return m.group(1).strip() if m else ''
txt=lambda h:re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
rows={}; links_in=collections.defaultdict(set); links_out={}
for p,s in pages.items():
    mi=s.find('<main'); me=s.find('</main>')
    main=s[mi:me] if mi>=0 else ''
    title=g(r'<title>(.*?)</title>',s); desc=g(r'<meta name="description" content="([^"]*)"',s)
    h1s=re.findall(r'<h1[^>]*>(.*?)</h1>',main,re.S)
    hs=[(int(a),txt(b).strip()) for a,b in re.findall(r'<h([1-6])[^>]*>(.*?)</h\1>',main,re.S)]
    skips=sum(1 for i in range(1,len(hs)) if hs[i][0]-hs[i-1][0]>1)
    body=re.sub(r'<(script|style|svg)[^>]*>.*?</\1>','',main,flags=re.S)
    words=len(txt(body).split())
    il=set(u.split('#')[0] for u in re.findall(r'href="(/[^"]*)"',main))
    il={u if u.endswith('/') or '.' in u.split('/')[-1] else u+'/' for u in il}
    for u in il: links_in[u].add(p)
    links_out[p]=il
    ext=re.findall(r'href="(https?://(?!www\.igamingdeveloper\.com)[^"]+)"',main)
    ext=[e for e in ext if 'wa.me' not in e]
    imgs=re.findall(r'<img[^>]*>',main); noalt=[i for i in imgs if 'alt=""' in i and 'class="emoji"' not in i or 'alt=' not in i]
    cta_contact=len(re.findall(r'href="/contact/"',main)); wa=len(re.findall(r'wa\.me',s))
    schema=re.findall(r'"@type":"([A-Za-z]+)"',s)
    faq=len(re.findall(r'"@type":"Question"',s))
    rows[p]=dict(title=title,tl=len(title),desc=desc,dl=len(desc),h1=len(h1s),h1t=txt(h1s[0]).strip() if h1s else '',h2=sum(1 for l,_ in hs if l==2),skips=skips,words=words,
        canon=g(r'<link rel="canonical" href="([^"]*)"',s),og=bool(re.search(r'property="og:image"',s)),tw=bool(re.search(r'name="twitter:card"',s)),
        schema=sorted(set(schema)),faq=faq,ext=len(ext),int_out=len(il),cta_contact=cta_contact,wa=wa,noalt=len(noalt),
        robots=g(r'<meta name="robots" content="([^"]*)"',s),lang=bool(re.search(r'<html[^>]*lang=',s)),viewport='viewport' in s,
        author=bool(re.search(r'Kshitij|Reviewed|reviewed|Last updated|Updated',main)),date=g(r'(?:dateModified|datePublished)":"([^"]+)"',s))
# link depth
depth={'/':0}; q=['/']
while q:
    c=q.pop(0)
    for u in links_out.get(c,()):
        if u in pages and u not in depth: depth[u]=depth[c]+1; q.append(u)
# broken internal links (site-wide incl header/footer)
broken=collections.defaultdict(set)
for p,s in pages.items():
    for u in set(re.findall(r'href="(/[^"#?]*)"',s)):
        uu=u if u.endswith('/') or '.' in u.split('/')[-1] else u+'/'
        if uu not in pages and not os.path.exists(uu.lstrip('/')) and uu not in('/',): broken[p].add(u)
sm=open('sitemap.xml',encoding='utf-8').read(); smu=set(re.findall(r'<loc>https://www.igamingdeveloper.com([^<]*)</loc>',sm))
tc=collections.Counter(r['title'] for r in rows.values()); dc=collections.Counter(r['desc'] for r in rows.values())
out=[]; P=out.append
P("# igamingdeveloper.com — Technical / On-page / CTA audit (auto-generated)\n")
P(f"Pages audited: {len(rows)} | in sitemap: {len(smu)}\n")
P("## Per-page table\n\n| Page | Words | Title len | Desc len | H1 | H2 | Int out | In | Ext | Depth | CTA→/contact | FAQ |\n|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|")
for p,r in sorted(rows.items(),key=lambda x:x[1]['words']):
    P(f"| {p} | {r['words']} | {r['tl']} | {r['dl']} | {r['h1']} | {r['h2']} | {r['int_out']} | {len(links_in.get(p,()))} | {r['ext']} | {depth.get(p,'-')} | {r['cta_contact']} | {r['faq']} |")
P("\n## Issues\n")
def issue(sev,msg,pgs): 
    if pgs: P(f"- **[{sev}]** {msg}: "+", ".join(sorted(pgs))[:600])
issue('HIGH','Thin (<1000 words) non-utility pages',[p for p,r in rows.items() if r['words']<1000 and p not in('/contact/','/privacy-policy/','/terms/','/responsible-gaming/','/blog/')])
issue('MED','Title >60 chars',[p for p,r in rows.items() if r['tl']>60]); issue('MED','Title <30 chars',[p for p,r in rows.items() if r['tl']<30])
issue('MED','Meta description >160',[p for p,r in rows.items() if r['dl']>160]); issue('MED','Meta description <110',[p for p,r in rows.items() if r['dl']<110])
issue('HIGH','Duplicate titles',[p for p,r in rows.items() if tc[r['title']]>1]); issue('HIGH','Duplicate meta descriptions',[p for p,r in rows.items() if dc[r['desc']]>1])
issue('HIGH','H1 count != 1',[p for p,r in rows.items() if r['h1']!=1]); issue('LOW','Heading level skips (h2->h4 etc.)',[p for p,r in rows.items() if r['skips']])
issue('HIGH','Canonical missing or not self',[p for p,r in rows.items() if r['canon']!=SITE+p]); issue('MED','No og:image',[p for p,r in rows.items() if not r['og']]); issue('LOW','No twitter:card',[p for p,r in rows.items() if not r['tw']])
issue('HIGH','Not in sitemap',[p for p in rows if p not in smu and p!='/404/']); issue('HIGH','In sitemap but no page',[p for p in smu if p not in rows])
issue('HIGH','Orphan (no internal in-links from main content)',[p for p in rows if p!='/' and not links_in.get(p)]); issue('MED','Only 1-2 in-links',[p for p in rows if p!='/' and 0<len(links_in.get(p,()))<=2])
issue('MED','Click depth >=3',[p for p,d in depth.items() if d>=3])
issue('HIGH','Broken internal links',[f"{p}->{','.join(sorted(b))}" for p,b in broken.items()])
issue('MED','No external authority links',[p for p,r in rows.items() if r['ext']==0 and r['words']>1200])
issue('MED','No FAQ schema questions',[p for p,r in rows.items() if r['faq']==0]); issue('MED','No visible author/updated signal',[p for p,r in rows.items() if not r['author'] and r['words']>800])
issue('HIGH','No CTA link to /contact/ in main',[p for p,r in rows.items() if r['cta_contact']==0 and p not in('/contact/',)]); issue('MED','>6 CTA links to /contact/',[p for p,r in rows.items() if r['cta_contact']>6])
issue('MED','Images missing alt',[p for p,r in rows.items() if r['noalt']])
issue('LOW','robots meta noindex',[p for p,r in rows.items() if 'noindex' in r['robots']])
P("\n## Title/H1 list (cannibalisation + keyword check)\n")
for p,r in sorted(rows.items()): P(f"- {p} | T: {r['title']} | H1: {r['h1t']}")
open('tools/audit-report.md','w',encoding='utf-8').write("\n".join(out))
json.dump({'rows':rows,'depth':depth,'links_in':{k:sorted(v) for k,v in links_in.items()}},open('tools/audit.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("\n".join(out[:75]))
