"""Splice a long-form article fragment into an existing page.
usage: python tools/apply_article.py <slug>
 tools/articles/<slug>.html      new <section>… blocks, inserted before <section id="process"> (or #faq)
 tools/articles/<slug>.faq.json  [{"q":..,"a":..}] extra FAQs (HTML + FAQPage JSON-LD)
 tools/articles/<slug>.meta.json optional {"title","desc","h1_html","dek"} overrides
Idempotent: previous insert is replaced (markers)."""
import re,sys,json,html,datetime
slug=sys.argv[1]; f=f"{slug}/index.html"
s=open(f,encoding='utf-8').read()
frag=open(f"tools/articles/{slug}.html",encoding='utf-8').read().strip()
S,E='<!--art:start-->','<!--art:end-->'
if S in s: s=re.sub(re.escape(S)+'.*?'+re.escape(E),'',s,flags=re.S)
anchor='<section id="process">' if '<section id="process">' in s else '<section id="faq">'
s=s.replace(anchor,S+frag+E+anchor,1)
# byline date
s=re.sub(r'last reviewed [A-Z][a-z]+ 20\d\d','last reviewed December 2026',s)
# dateModified
s=re.sub(r'("dateModified":")[^"]+',r'\g<1>2026-12-11',s)
# meta overrides
try:
    m=json.load(open(f"tools/articles/{slug}.meta.json",encoding='utf-8'))
except FileNotFoundError: m={}
if 'title' in m:
    old=re.search(r'<title>(.*?)</title>',s).group(1)
    s=s.replace(old,m['title'])
if 'desc' in m:
    od=re.search(r'<meta name="description" content="([^"]*)"',s).group(1)
    s=s.replace(od,html.escape(m['desc'],quote=True))
# FAQ
try: faqs=json.load(open(f"tools/articles/{slug}.faq.json",encoding='utf-8'))
except FileNotFoundError: faqs=[]
if faqs:
    existing=set(re.findall(r'<summary>(.*?)<span class="pm">',s))
    add=[x for x in faqs if html.escape(x['q'],quote=False) not in existing and x['q'] not in existing]
    det=''.join(f'<details class="reveal"><summary>{html.escape(x["q"],quote=False)}<span class="pm">+</span></summary><div class="ans">{x["a"]}</div></details>' for x in add)
    s=s.replace('</details></div></div></section><section><div class="wrap"><div class="sec-head"><div><span class="eyebrow reveal">Keep exploring',det.join(['</details>','</div></div></section><section><div class="wrap"><div class="sec-head"><div><span class="eyebrow reveal">Keep exploring']) if det else '</details></div></div></section><section><div class="wrap"><div class="sec-head"><div><span class="eyebrow reveal">Keep exploring',1) if det else s
    def addld(mm):
        d=json.loads(mm.group(1))
        for n in d.get('@graph',[d]):
            if n.get('@type')=='FAQPage':
                have={q['name'] for q in n['mainEntity']}
                for x in add:
                    if x['q'] not in have: n['mainEntity'].append({"@type":"Question","name":x['q'],"acceptedAnswer":{"@type":"Answer","text":re.sub(r'<[^>]+>','',x['a'])}})
        return '<script type="application/ld+json">'+json.dumps(d,ensure_ascii=False,separators=(',',':'))+'</script>'
    s=re.sub(r'<script type="application/ld\+json">(.*?)</script>',addld,s,flags=re.S)
open(f,'w',encoding='utf-8',newline='').write(s)
body=re.sub(r'<(script|style|svg)[^>]*>.*?</\1>','',s[s.index('<main'):s.index('</main>')],flags=re.S)
print(slug,'words now:',len(re.sub(r'<[^>]+>',' ',body).split()),'faqs added:',len(faqs))
