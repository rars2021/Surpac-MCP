"""surpac-mcp: servidor MCP (stdio) para cargar y mostrar sondajes en GEOVIA Surpac 2026.

    .venv\\Scripts\\python.exe surpac-mcp\\server\\server.py

Canal: control remoto de Surpac (TCL por TCP; puerto en la memoria compartida GemcomSharedMemory<pid>). Todo lo
hace Surpac: crear la base (DHL DATABASE DEFINITION), insertar filas (SclInsert), estilos, dibujar (Display
Drillholes) y vistas (SclViewport). El MCP solo arma el TCL, valida los CSV y captura la ventana (PrintWindow).
Entorno: SURPAC_MCP_OUT (capturas; por defecto <raiz>\\_salidas), SURPAC_PID (fijar instancia).
"""
import csv
import os
import re
import time
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import captura as K
import sondajes as D
import surpac_client as S

RAIZ = Path(__file__).resolve().parents[2]
SALIDAS = Path(os.environ.get("SURPAC_MCP_OUT", RAIZ / "_salidas"))
SALIDAS.mkdir(parents=True, exist_ok=True)
REFMAN = RAIZ / "_inventario" / "refman_txt"
KB = RAIZ / "KB_Surpac"

mcp = MCPServer(
    "surpac",
    instructions=(
        "Opera GEOVIA Surpac 2026 abierto por el usuario para ingresar datos de sondajes y mostrarlos. Flujo: "
        "surpac_status -> (set_workdir) -> import_drillholes (crea la base, carga collar/survey/assay desde CSV y "
        "dibuja) o paso a paso db_create / import_csv / db_summary / display_drillholes -> set_view -> capture. "
        "Todo lo ejecuta Surpac por su control remoto TCL. Sobrescribir una base existente exige confirm=true. "
        "Dudas de Surpac/SCL: kb_search sobre el manual oficial."),
)
RO = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
RW = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)


def _tool(anot):
    def deco(fn):
        import functools

        @functools.wraps(fn)
        def env(*a, **k):
            try:
                return fn(*a, **k)
            except (ValueError, S.SurpacError, FileNotFoundError, OSError) as e:
                raise ToolError(str(e)) from e
        return mcp.tool(annotations=anot)(env)
    return deco


tool, tool_rw = _tool(RO), _tool(RW)


def _sp(timeout=900):
    pid = os.environ.get("SURPAC_PID")
    return S.Surpac(pid=int(pid) if pid else None, timeout=timeout)


def _q(s):
    return "{" + str(s).replace("\\", "/") + "}"


TCL_ESTADO = r"""
set __o [dict create workdir [pwd] version [SclVersionId] activa [SclGetActiveDatabase]]
set __l {}
for {set __i 0} {$__i < [sclDatabases SclCountItems]} {incr __i} { sclDatabases SclGetItem __d $__i; lappend __l [$__d SclGetId] }
dict set __o conectadas $__l
set __o
"""


def _dict_tcl(txt):
    partes, out = re.findall(r"\{[^{}]*\}|\S+", txt), {}
    for i in range(0, len(partes) - 1, 2):
        out[partes[i]] = partes[i + 1].strip("{}")
    return out


# ---------------------------------------------------------------- estado

@tool
def surpac_status() -> dict:
    """Sesiones de Surpac abiertas (pid, puerto de control remoto) y, para la que usa el MCP: version, carpeta de
    trabajo, base de sondajes activa y bases conectadas."""
    inst = S.instancias()
    if not inst:
        raise ValueError("no hay Surpac abierto")
    s = _sp(30)
    d = _dict_tcl(s.run(TCL_ESTADO))
    d.update({"pid": s.pid, "port": s.port, "instancias": inst})
    return d


@tool_rw
def set_workdir(path: str) -> dict:
    """Cambia la carpeta de trabajo de Surpac (donde se crean/buscan las bases .ddb)."""
    p = Path(path)
    if not p.is_dir():
        raise ValueError("no existe la carpeta %s" % p)
    return {"workdir": _sp(30).run("cd %s; pwd" % _q(p))}


@tool_rw
def run_scl(script: str, confirm: bool = False) -> dict:
    """Ejecuta TCL/SCL arbitrario en Surpac (dentro de catch: los errores vuelven como error de la tool, sin abrir
    dialogos). exec, file delete, exit o SclFunction "DELETE..." exigen confirm=true."""
    if not confirm and re.search(r"\b(exec|exit|file\s+delete)\b|SclFunction\s+\"(DELETE|CLEAR)", script, re.I):
        raise ValueError("el script borra o ejecuta procesos; repetir con confirm=true")
    return {"result": _sp().run(script)}


# ---------------------------------------------------------------- base de datos

def _existe_db(nombre):
    wd = Path(_sp(30).run("pwd"))
    return wd, [f for f in (wd / (nombre + e) for e in (".ddb", ".mdb", ".accdb")) if f.exists()]


@tool_rw
def db_create(name: str, sample_table: str = "assay", db_type: str = "access", confirm: bool = False) -> dict:
    """Crea con Surpac una base de sondajes nueva en la carpeta de trabajo: tablas collar, survey, translation,
    styles y <sample_table> (interval) con los campos opcionales del formato de este proyecto (hole_type, company,
    au, ag...). Si ya existe exige confirm=true (la desconecta y la reemplaza)."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,17}", name):
        raise ValueError("nombre invalido (letras, numeros y _; max 18)")
    s = _sp()
    wd, previos = _existe_db(name)
    if previos and not confirm:
        raise ValueError("ya existe %s; usar confirm=true para reemplazarla" % ", ".join(map(str, previos)))
    s.run(D.TCL_CERRAR_TODO)
    for f in previos:
        f.unlink()
    r = s.run(D.tcl_crear(name, db_type, sample_table))
    if r.strip() != "0":
        raise ValueError("Surpac no creo la base (SclFunction devolvio %s)" % r)
    return {"database": name, "workdir": str(wd), "archivos": [f.name for f in wd.glob(name + ".*")],
            "estado": _dict_tcl(s.run(TCL_ESTADO))}


@tool_rw
def db_connect(name: str) -> dict:
    """Conecta (abre) una base existente de la carpeta de trabajo y la deja activa."""
    s = _sp()
    s.run(D.TCL_CERRAR_TODO)
    s.run(D.tcl_conectar(name))
    return _dict_tcl(s.run(TCL_ESTADO))


@tool_rw
def db_disconnect() -> dict:
    """Desconecta las bases de sondajes."""
    s = _sp()
    s.run(D.TCL_CERRAR_TODO)
    return _dict_tcl(s.run(TCL_ESTADO))


@tool
def db_summary(tables: list[str] | None = None) -> dict:
    """Filas y sondajes distintos por tabla en la base activa (consulta hecha por Surpac)."""
    t = tables or ["collar", "survey", "assay"]
    r = _sp().run(D.TCL_CONTAR % " ".join(t)).split()
    return {r[i]: {"filas": int(r[i + 1]), "sondajes": int(r[i + 2])} for i in range(0, len(r), 3)}


# ---------------------------------------------------------------- carga

def _leer_csv(p):
    raw = Path(p).read_bytes()
    enc = "utf-8-sig"
    try:
        raw.decode(enc)
    except UnicodeDecodeError:
        enc = "latin-1"
    filas = list(csv.reader(raw.decode(enc).splitlines()))
    return enc, filas[0], filas[1:]


def validar(collar_csv, survey_csv, assay_csv):
    """Chequeos previos a la carga (no modifica nada)."""
    _e, hc, c = _leer_csv(collar_csv)
    _e, hs, s = _leer_csv(survey_csv)
    _e, ha, a = _leer_csv(assay_csv)
    ic = {r[0]: float(r[hc.index("LENGTH")]) for r in c if r}
    out = {"collar": len(c), "survey": len(s), "assay": len(a), "sondajes": len(ic)}
    out["survey_sin_collar"] = sorted({r[0] for r in s if r and r[0] not in ic})
    out["assay_sin_collar"] = sorted({r[0] for r in a if r and r[0] not in ic})
    out["collar_sin_survey"] = sorted(set(ic) - {r[0] for r in s if r})
    out["duplicados_collar"] = len(c) - len(ic)
    out["duplicados_survey"] = len(s) - len({(r[0], r[1]) for r in s if r})
    out["duplicados_assay"] = len(a) - len({(r[0], r[1]) for r in a if r})
    i_f, i_t = ha.index("FROM"), ha.index("TO")
    out["assay_fuera_de_largo"] = sum(1 for r in a if r and r[0] in ic and float(r[i_t]) > ic[r[0]] + 0.01)
    out["assay_desde_mayor_hasta"] = sum(1 for r in a if r and float(r[i_f]) >= float(r[i_t]))
    return out


@tool
def validate_drillhole_csv(collar_csv: str, survey_csv: str, assay_csv: str) -> dict:
    """Revisa los CSV de collar/survey/assay antes de cargar: conteos, huerfanos, duplicados de indice y muestras
    fuera del largo del sondaje."""
    return validar(collar_csv, survey_csv, assay_csv)


def _cargar(s, tabla, csv_path, mapeo, omitir=()):
    enc, _h, _r = _leer_csv(csv_path)
    tenc = "iso8859-1" if enc == "latin-1" else "utf-8"
    t = time.time()
    n, om, err, primer = (re.findall(r"\{[^{}]*\}|\S+", s.run(D.tcl_cargar(tabla, csv_path, mapeo, tenc, omitir)))
                          + ["", "", "", ""])[:4]
    return {"tabla": tabla, "insertadas": int(n), "omitidas": int(om), "errores": int(err),
            "primer_error": primer.strip("{}") or None, "segundos": round(time.time() - t, 1)}


@tool_rw
def import_csv(table: str, csv_path: str, mapping: dict[str, str], skip_hole_ids: list[str] | None = None) -> dict:
    """Inserta un CSV en una tabla de la base activa con SclInsert (lo hace Surpac). mapping: campo_surpac ->
    columna_csv, o "=VALOR" para una constante (p.ej. {"hole_path": "=CURVED"}). Columnas por indice: "#13"."""
    mapeo = []
    for campo, col in mapping.items():
        if col.startswith("="):
            mapeo.append((campo, None, col))
        elif col.startswith("#"):
            mapeo.append((campo, col[1:], "num"))
        else:
            mapeo.append((campo, col, "txt"))
    return _cargar(_sp(), table, csv_path, mapeo, skip_hole_ids or ())


@tool_rw
def import_drillholes(database: str, collar_csv: str, survey_csv: str, assay_csv: str, display: bool = True,
                      confirm: bool = False) -> dict:
    """Flujo completo con el formato de este proyecto (BHID, XCOLLAR..., AT/BRG/DIP, FROM/TO/AU_PPM/AG_PPM):
    valida los CSV, crea la base en Surpac, carga collar -> survey -> assay (omite surveys sin collar), define
    estilos de Au, cuenta lo cargado y, si display, dibuja los sondajes coloreados por Au."""
    v = validar(collar_csv, survey_csv, assay_csv)
    creada = db_create(database, confirm=confirm)
    s = _sp()
    cargas = [_cargar(s, "collar", collar_csv, D.COLLAR_MAP),
              _cargar(s, "survey", survey_csv, D.SURVEY_MAP, v["survey_sin_collar"]),
              _cargar(s, "assay", assay_csv, D.ASSAY_MAP, v["assay_sin_collar"])]
    estilos = s.run(D.tcl_estilos())
    out = {"validacion": v, "base": creada, "cargas": cargas, "estilos_au": int(estilos), "resumen": db_summary()}
    if display:
        out["display"] = display_drillholes(database)
    return out


# ---------------------------------------------------------------- dibujo y vistas

@tool_rw
def display_drillholes(database: str = "", color_table: str = "assay", color_field: str = "au",
                       collar_label: str = "hole_id", sample_label: str = "", rescale: bool = True,
                       label_size: float = 2.0) -> dict:
    """Dibuja todos los sondajes de la base activa con Display Drillholes de Surpac: trazas coloreadas segun los
    estilos de color_table.color_field, marcador y etiqueta de collar (label_size en metros), etiquetas de muestra opcionales."""
    s = _sp()
    nombre = database or Path(s.run("SclGetActiveDatabase")).stem
    if not nombre:
        raise ValueError("no hay base activa")
    s.run(D.tcl_mostrar(nombre, color_table, color_field, collar_label or "", sample_label or None,
                        rescale=rescale, label_size=label_size))
    s.run('SclFunction "ZOOM ALL" {}')
    return {"database": nombre, "color": "%s.%s" % (color_table, color_field)}


_VISTAS = {"plan": "plan", "section": "section", "longsection": "longSection", "zoomall": "zoomAll",
           "reset": "resetView"}


@tool_rw
def set_view(view: str = "zoomall", orbit_up: int = 0, orbit_left: int = 0, zoom_in: int = 0) -> dict:
    """Vista del viewport activo: plan, section, longsection, zoomall o reset; luego orbita (pasos del incremento
    de rotacion de Surpac; negativos = sentido contrario) y acerca."""
    v = _VISTAS.get(view.lower())
    if not v:
        raise ValueError("view: %s" % ", ".join(_VISTAS))
    cmds = ["set __vp [SclViewport getActive]", "SclViewport %s $__vp" % v]
    for n, pos, neg in ((orbit_up, "orbitUp", "orbitDown"), (orbit_left, "orbitLeft", "orbitRight"),
                        (zoom_in, "zoomIn", "zoomOut")):
        cmds += ["SclViewport %s $__vp" % (pos if n > 0 else neg)] * abs(n)
    cmds.append("SclGraphicsUpdateDisplay")
    _sp(60).run("\n".join(cmds))
    return {"view": v, "orbit_up": orbit_up, "orbit_left": orbit_left, "zoom_in": zoom_in}


@tool_rw
def capture(name: str = "", area: str = "grafico") -> dict:
    """Captura la ventana de Surpac sin tomar el mouse ni el foco (PrintWindow). area: "grafico" (solo el
    viewport) o "ventana". Devuelve la ruta del PNG en la carpeta de salidas."""
    s = _sp(30)
    vs = [h for h, t, p in K.ventanas("GEOVIA Surpac", pid=s.pid)]
    if not vs:
        raise ValueError("no encuentro la ventana de Surpac (pid %s)" % s.pid)
    time.sleep(1)
    ruta = SALIDAS / ("%s.png" % (name or time.strftime("surpac_%Y%m%d_%H%M%S")))
    K.capturar(vs[0], str(ruta))
    if area == "grafico":
        K.recortar_grafico(str(ruta))
    return {"path": str(ruta)}


# ---------------------------------------------------------------- conocimiento

@tool
def kb_search(query: str, limit: int = 8) -> dict:
    """Busca en el manual oficial de Surpac (texto extraido) y en KB_Surpac. Devuelve ruta y fragmento."""
    pal = [p.lower() for p in re.findall(r"\w+", query) if len(p) > 2]
    res = []
    for base in (KB, REFMAN):
        for p in base.rglob("*.*"):
            if p.suffix.lower() not in (".txt", ".md", ".tcl"):
                continue
            t = p.read_text(encoding="utf-8", errors="replace")
            tl = t.lower()
            score = sum(tl.count(w) for w in pal) + (20 if all(w in tl for w in pal) else 0)
            if score:
                i = max(0, min((tl.find(w) for w in pal if w in tl), default=0) - 150)
                res.append({"path": str(p.relative_to(RAIZ)), "score": score, "fragmento": " ".join(t[i:i + 500].split())})
    res.sort(key=lambda r: -r["score"])
    return {"results": res[:limit]}


@tool
def surpac_functions(query: str, limit: int = 20) -> dict:
    """Busca en el catalogo de funciones de Surpac (1077 nombres del Function Chooser, generado desde el manual por
    scripts/catalogos.py): nombre para SclFunction, ruta de menu y paginas del manual (leer con kb_read)."""
    import json
    cat = json.loads((RAIZ / "_inventario" / "funciones.json").read_text(encoding="utf-8"))
    pal = [w.lower() for w in re.findall(r"\w+", query)]
    res = []
    for e in cat:
        txt = (e["funcion"] + " " + e["titulo"] + " " + e["menu"]).lower()
        if all(w in txt for w in pal):
            res.append({"funcion": e["funcion"], "titulo": e["titulo"], "menu": e["menu"],
                        "paginas": ["_inventario/refman_txt/" + p.replace("\\", "/") for p in e["paginas"]]})
    return {"total": len(res), "results": res[:limit]}


@tool
def kb_read(path: str, max_chars: int = 12000) -> dict:
    """Lee un documento devuelto por kb_search."""
    p = (RAIZ / path).resolve()
    if RAIZ not in p.parents:
        raise ValueError("ruta fuera del proyecto")
    return {"path": path, "text": p.read_text(encoding="utf-8", errors="replace")[:max_chars]}


if __name__ == "__main__":
    mcp.run("stdio")
