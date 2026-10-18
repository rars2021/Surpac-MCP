"""Catalogos para ampliar el MCP: funciones de Surpac (manual), formularios clasicos (share/hmf) y comandos SCL.

Salidas en _inventario/:
  funciones.json / funciones.csv   nombre de funcion (Function Chooser) -> pagina del manual, ruta de menu
  formularios.json                 frmNNNNN -> titulo y campos (para escribir SclFunction)
  scl_comandos.json                comando Scl* -> pagina del manual y sinopsis
"""
import csv
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
REF = RAIZ / "_inventario" / "refman_txt"
HMF = Path(r"C:\Program Files\GEOVIA\Surpac\79_x64\share\hmf")
INV = RAIZ / "_inventario"

# ---- funciones del Function Chooser
funciones = {}
for p in REF.rglob("*.txt"):
    t = p.read_text(encoding="utf-8", errors="replace")
    titulo = t.splitlines()[0].strip() if t else ""
    menu = ""
    m = re.search(r"\bChoose\s*\n(.*?)(?:\n\s*,?\s*or\.\.\.|\nIn the)", t, re.S)
    if m:
        bloque = re.sub(r"\s*\n\s*>\s*\n?\s*", " > ", m.group(1))  # "A\n > \nB" -> "A > B"
        rutas = [ln.strip(" ,") for ln in bloque.splitlines() if ">" in ln]
        menu = " | ".join(rutas)
    for f in re.findall(r"type\s+([A-Z][A-Z0-9 _/\-]{2,}?),\s+and\s+press", t):
        f = " ".join(f.split())
        e = funciones.setdefault(f, {"funcion": f, "paginas": [], "titulo": titulo, "menu": menu})
        rel = str(p.relative_to(REF))
        if rel not in e["paginas"]:
            e["paginas"].append(rel)
lista = sorted(funciones.values(), key=lambda e: e["funcion"])
(INV / "funciones.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
with open(INV / "funciones.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(["funcion", "titulo", "menu", "paginas"])
    for e in lista:
        w.writerow([e["funcion"], e["titulo"], e["menu"], " | ".join(e["paginas"])])

# ---- formularios clasicos
forms = []
for p in sorted(HMF.glob("*.def")):
    t = p.read_text(encoding="latin-1", errors="replace")
    m = re.search(r'\(form\s+"([^"]+)"', t)
    h = re.search(r'\(heading\s+"([^"]*)"', t)
    campos = []
    for c in re.finditer(r'\(field\s+"([^"]+)"(.*?)(?=\(field\s+"|\Z)', t, re.S):
        vals = re.search(r"\(value_in\s+([^)]*)\)", c.group(2))
        dft = re.search(r'\(default\s+"([^"]*)"', c.group(2))
        campos.append({"campo": c.group(1), "valores": re.findall(r'"([^"]*)"', vals.group(1)) if vals else None,
                       "default": dft.group(1) if dft else None})
    bloques = re.findall(r'\(scroll_block\s+"?([^"\s(]*)', t)
    forms.append({"archivo": p.name, "form": "frm" + (m.group(1) if m else p.stem[3:]),
                  "titulo": h.group(1) if h else "", "campos": campos,
                  "bloques_repetibles": [b or "(sin nombre: scroll_N)" for b in bloques]})
(INV / "formularios.json").write_text(json.dumps(forms, ensure_ascii=False, indent=1), encoding="utf-8")

# ---- comandos SCL
scl = {}
for p in (REF / "scl").glob("*.txt"):
    t = p.read_text(encoding="utf-8", errors="replace")
    for c in sorted(set(re.findall(r"\bScl[A-Z][A-Za-z0-9]+", t))):
        e = scl.setdefault(c, {"comando": c, "paginas": [], "sinopsis": ""})
        e["paginas"].append(p.name)
        s = re.search(r"Synopsis\s*\n(.+)", t)
        if s and c in s.group(1) and not e["sinopsis"]:
            e["sinopsis"] = s.group(1).strip()
(INV / "scl_comandos.json").write_text(json.dumps(sorted(scl.values(), key=lambda e: e["comando"]),
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
print(len(lista), "funciones;", len(forms), "formularios;", len(scl), "comandos SCL")
