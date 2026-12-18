"""Zip backend/src into a Lambda bundle with POSIX paths; print the content-hashed object name."""
import hashlib, os, sys, zipfile
src = os.path.join(os.path.dirname(__file__), "..", "backend", "src")
out = sys.argv[1]
files = []
for root, dirs, names in os.walk(src):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for n in names:
        if n.endswith(".py"):
            full = os.path.join(root, n)
            files.append((os.path.relpath(full, src).replace(os.sep, "/"), full))
h = hashlib.sha256()
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for arc, full in sorted(files):
        data = open(full, "rb").read()
        h.update(arc.encode() + data)
        zi = zipfile.ZipInfo(arc, date_time=(2026, 12, 18, 0, 0, 0))
        zi.external_attr = 0o644 << 16
        z.writestr(zi, data, zipfile.ZIP_DEFLATED)
print(f"backend-{h.hexdigest()[:12]}.zip")
