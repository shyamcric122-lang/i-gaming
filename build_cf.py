"""Build the deployable site into dist/ (Cloudflare Workers static assets).

Source HTML stays human-readable; this script produces the fast version:
  - self-hosted fonts (no Google Fonts round trips), preloaded + font-display:swap
  - self-hosted emoji SVGs (no jsDelivr), self-hosted Lenis (no unpkg)
  - minified CSS (inlined, no render-blocking request) and one minified, content-hashed JS bundle
  - Early-Hints-ready _headers (Link preloads, long immutable cache for hashed assets)
  - speculation rules (instant next-page prefetch), IndexNow key, llms-full.txt, fresh sitemap lastmod
Requires: cd buildtools && npm i   (esbuild, fonts, twemoji, lenis)
"""
import os, re, shutil, subprocess, hashlib, glob, datetime, html

SRC = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(SRC, "dist")
NM = os.path.join(SRC, "buildtools", "node_modules")
ESB = os.path.join(NM, ".bin", "esbuild.cmd" if os.name == "nt" else "esbuild")
SITE = "https://www.igamingdeveloper.com"
TODAY = datetime.date.today().isoformat()
INDEXNOW_KEY = "7c1e5b0a9d4f4e2c8a6b3d1f0e9a7c52"
SKIP = {".git", "dist", "content-drafts", ".htaccess", "package-lock.json", "build_cf.py", "node_modules",
        ".wrangler", "wrangler.jsonc", ".gitignore", ".assetsignore", "worker", "buildtools"}

def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8", newline="\n").write(s)
def esb(args, stdin=None):
    return subprocess.run([ESB] + args, input=stdin, capture_output=True, text=True, encoding="utf-8", check=True).stdout

# ---------- 1. copy site ----------
shutil.rmtree(DST, ignore_errors=True)
os.makedirs(DST)
for n in os.listdir(SRC):
    if n in SKIP: continue
    s, d = os.path.join(SRC, n), os.path.join(DST, n)
    shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)

# ---------- 2. fonts (self-hosted, latin) ----------
FONTS = [  # (family, variable package, weight range, preload)
    ("Unbounded", "unbounded", "200 900", True),
    ("Manrope", "manrope", "200 800", True),
    ("JetBrains Mono", "jetbrains-mono", "100 800", False),
]
face_css, preload_fonts = "", []
os.makedirs(os.path.join(DST, "assets", "fonts"), exist_ok=True)
for fam, pkg, wr_, pre in FONTS:
    fn = f"{pkg}-latin-wght-normal.woff2"
    shutil.copy(os.path.join(NM, "@fontsource-variable", pkg, "files", fn), os.path.join(DST, "assets", "fonts", fn))
    face_css += f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{wr_};font-display:swap;src:url(/assets/fonts/{fn}) format('woff2')}}"
    if pre and os.environ.get("PRELOAD", "1") == "1": preload_fonts.append(f"/assets/fonts/{fn}")

# ---------- 3. emoji (self-hosted) ----------
EMO = re.compile(r"https://cdn\.jsdelivr\.net/gh/jdecked/twemoji@15\.1\.0/assets/svg/([0-9a-f-]+\.svg)")
used = set()
for p in glob.glob(os.path.join(DST, "**", "*.html"), recursive=True):
    used.update(EMO.findall(rd(p)))
os.makedirs(os.path.join(DST, "assets", "e"), exist_ok=True)
for f in sorted(used):
    shutil.copy(os.path.join(NM, "@twemoji", "svg", f), os.path.join(DST, "assets", "e", f))

# ---------- 4. CSS + JS ----------
css = rd(os.path.join(DST, "assets", "styles.css"))
css = esb(["--minify", "--loader=css"], stdin=face_css + css).strip()
os.remove(os.path.join(DST, "assets", "styles.css"))

lenis = re.sub(r"//# sourceMappingURL=.*", "", rd(os.path.join(NM, "lenis", "dist", "lenis.min.js")))
bundle = esb(["--minify", "--target=es2019"], stdin=lenis + "\n;\n" + rd(os.path.join(DST, "assets", "app.js")))
h = hashlib.sha256(bundle.encode()).hexdigest()[:10]
JS = f"/assets/app.{h}.js"
wr(os.path.join(DST, JS.lstrip("/")), bundle)
os.remove(os.path.join(DST, "assets", "app.js"))

# ---------- 5. HTML rewrite ----------
LINK_CSS = '<link rel="stylesheet" href="/assets/styles.css" />'
JUNK = [
    re.compile(r'<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>\s*'),
    re.compile(r'<link rel="preconnect" href="https://cdn\.jsdelivr\.net"[^>]*>\s*'),
    re.compile(r'<link rel="preload" as="style" href="https://fonts\.googleapis\.com[^>]*>\s*'),
    re.compile(r'<noscript><link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*></noscript>\s*'),
    re.compile(r'<script src="https://unpkg\.com/lenis[^>]*></script>\s*'),
    re.compile(r"<!--(?!\[if).*?-->\s*", re.S),
]
font_pre = "".join(f'<link rel="preload" href="{u}" as="font" type="font/woff2" crossorigin>' for u in preload_fonts)
SPEC = '<script type="speculationrules">{"prefetch":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/assets/*"}}]},"eagerness":"moderate"}]}</script>'
n_html = 0
pages = []
for p in glob.glob(os.path.join(DST, "**", "*.html"), recursive=True):
    s = rd(p)
    s = EMO.sub(r"/assets/e/\1", s)
    for rx in JUNK: s = rx.sub("", s)
    s = s.replace('<script src="/assets/app.js" defer></script>', f'<script src="{JS}" defer></script>')
    if LINK_CSS in s:
        s = s.replace(LINK_CSS, font_pre + "<style>" + css + "</style>", 1)
    s = s.replace("</head>", SPEC + "\n</head>", 1)
    s = re.sub(r"\n{3,}", "\n\n", s)
    wr(p, s)
    n_html += 1
    rel = os.path.relpath(p, DST).replace("\\", "/")
    if rel not in ("404.html",):
        pages.append(rel)

# ---------- 6. crawler files ----------
# sitemap: fresh lastmod
sm = rd(os.path.join(DST, "sitemap.xml"))
sm = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{TODAY}</lastmod>", sm)
wr(os.path.join(DST, "sitemap.xml"), sm)

# robots: explicit welcome for search + AI bots, sitemap
wr(os.path.join(DST, "robots.txt"), f"""# robots.txt - {SITE}
User-agent: *
Allow: /

# Search + AI crawlers: explicitly welcome
User-agent: Googlebot
Allow: /
User-agent: Bingbot
Allow: /
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: Claude-SearchBot
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Applebot-Extended
Allow: /
User-agent: CCBot
Allow: /

Sitemap: {SITE}/sitemap.xml
""")

# IndexNow key file (proves ownership to Bing/Yandex/etc.)
wr(os.path.join(DST, f"{INDEXNOW_KEY}.txt"), INDEXNOW_KEY)

# llms-full.txt: clean plain text of every page for AI crawlers
def to_text(doc):
    m = re.search(r"<main[^>]*>(.*?)</main>", doc, re.S)
    body = m.group(1) if m else doc
    body = re.sub(r"<(script|style|svg|noscript)[^>]*>.*?</\1>", "", body, flags=re.S)
    body = re.sub(r"</(h[1-6]|p|li|tr|div|section|dt|dd)>", "\n", body)
    body = re.sub(r"<br\s*/?>", "\n", body)
    body = re.sub(r'<span class="line[^"]*">', " ", body)
    body = re.sub(r"</(td|th)>", " | ", body)
    body = re.sub(r"<h([1-6])[^>]*>", lambda m_: "\n" + "#" * int(m_.group(1)) + " ", body)
    body = re.sub(r"<li[^>]*>", "- ", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t]+", " ", body)
    return re.sub(r"\n\s*\n+", "\n\n", body).strip()

parts = [f"# iGamingDeveloper.com - full content index\n\nSource: {SITE}/ (generated {TODAY}). One section per page.\n"]
for rel in sorted(pages, key=lambda r: (r != "index.html", r)):
    doc = rd(os.path.join(DST, rel))
    t = re.search(r"<title>(.*?)</title>", doc, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', doc)
    url = SITE + "/" + (rel[:-10] if rel.endswith("index.html") else rel)
    parts.append(f"\n---\n\n## {html.unescape(t.group(1)).strip() if t else rel}\nURL: {url}\n" + (f"Summary: {html.unescape(d.group(1))}\n" if d else "") + "\n" + to_text(doc) + "\n")
wr(os.path.join(DST, "llms-full.txt"), "".join(parts))

# ---------- 7. headers ----------
links = [f"<{JS}>; rel=preload; as=script"] + [f"<{u}>; rel=preload; as=font; type=font/woff2; crossorigin" for u in preload_fonts]
hdr = "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
hdr += "".join(f"  Link: {l}\n" for l in links)
hdr += f"  Link: <{SITE}/sitemap.xml>; rel=sitemap\n"
hdr += "/assets/*\n  Cache-Control: public, max-age=31536000, immutable\n"
wr(os.path.join(DST, "_headers"), hdr)

tot = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DST) for f in fs)
print(f"html:{n_html} emoji:{len(used)} css:{len(css)//1024}KB js:{len(bundle)//1024}KB total:{tot//1024}KB js={JS}")
