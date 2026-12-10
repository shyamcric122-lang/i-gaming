"""Copy deployable site files into dist/ for Cloudflare Pages (excludes repo-only files)."""
import os, shutil
SRC = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(SRC, "dist")
SKIP = {".git", "dist", "content-drafts", ".htaccess", "package-lock.json", "build_cf.py", "node_modules", ".wrangler", "wrangler.jsonc", ".gitignore", ".assetsignore", "worker"}
shutil.rmtree(DST, ignore_errors=True)
os.makedirs(DST)
for n in os.listdir(SRC):
    if n in SKIP:
        continue
    s, d = os.path.join(SRC, n), os.path.join(DST, n)
    shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)
print("files:", sum(len(f) for _, _, f in os.walk(DST)))

# Perf: inline the main stylesheet into every HTML page (removes the render-blocking CSS request).
import re
css = open(os.path.join(DST, "assets", "styles.css"), encoding="utf-8").read()
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
css = re.sub(r"\s*\n\s*", "\n", css).strip()
LINK = '<link rel="stylesheet" href="/assets/styles.css" />'
inl = 0
for root, _, files in os.walk(DST):
    for f in files:
        if f.endswith(".html"):
            p = os.path.join(root, f)
            h = open(p, encoding="utf-8").read()
            if LINK in h:
                open(p, "w", encoding="utf-8").write(h.replace(LINK, "<style>" + css + "</style>", 1))
                inl += 1
print("css inlined:", inl)
