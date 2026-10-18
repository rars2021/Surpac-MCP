"""Convierte el manual HTML de Surpac (share/refman/english/Content/Surpac) a texto plano en _inventario/refman_txt."""
import html, re, sys
from pathlib import Path
SRC = Path(r"C:\Program Files\GEOVIA\Surpac\79_x64\share\refman\english\Content\Surpac")
DST = Path(__file__).resolve().parents[1] / "_inventario" / "refman_txt"
TAG = re.compile(r"<(script|style)\b.*?</\1>|<!--.*?-->|<[^>]+>", re.S | re.I)
n = 0
for p in SRC.rglob("*.htm"):
    t = p.read_text(encoding="utf-8", errors="replace")
    t = html.unescape(TAG.sub("\n", t))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t).strip()
    out = DST / p.relative_to(SRC).with_suffix(".txt")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(t, encoding="utf-8")
    n += 1
print(n, "archivos ->", DST)
