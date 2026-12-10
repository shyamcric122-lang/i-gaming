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
