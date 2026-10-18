"""Prueba de extremo a extremo: habla MCP (JSON-RPC por stdio) con server.py, contra una Surpac de PRUEBAS.

    set SURPAC_PID=<pid de una Surpac que no sea la del usuario>
    .venv\\Scripts\\python.exe surpac-mcp\\tests\\test_mcp_e2e.py <carpeta_trabajo>
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DAT = RAIZ / "datos"
CARP = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "_salidas" / "e2e")
os.makedirs(CARP, exist_ok=True)
if not os.environ.get("SURPAC_PID"):
    sys.exit("definir SURPAC_PID con una instancia de pruebas")
LOG = RAIZ / "_salidas" / "e2e_server.log"
p = subprocess.Popen([sys.executable, str(RAIZ / "surpac-mcp" / "server" / "server.py")], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=open(LOG, "w"), text=True, encoding="utf-8",
                     creationflags=subprocess.CREATE_NO_WINDOW)
_id = 0


def rpc(method, params=None, notify=False):
    global _id
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    if not notify:
        _id += 1
        msg["id"] = _id
    p.stdin.write(json.dumps(msg) + "\n")
    p.stdin.flush()
    if notify:
        return None
    while True:
        r = json.loads(p.stdout.readline())
        if r.get("id") == _id:
            if "error" in r:
                raise RuntimeError(r["error"])
            return r["result"]


def tool(_tn, **args):
    r = rpc("tools/call", {"name": _tn, "arguments": args})
    txt = r["content"][0]["text"] if r.get("content") else ""
    if r.get("isError"):
        return {"__error__": txt}
    return r.get("structuredContent") or json.loads(txt)


fallos = 0


def check(nombre, cond, detalle=""):
    global fallos
    print(("OK   " if cond else "FALLA") + " " + nombre + ("" if cond else "  -> " + str(detalle)[:700]))
    fallos += 0 if cond else 1


try:
    rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "e2e", "version": "0"}})
    rpc("notifications/initialized", notify=True)
    tools = [t["name"] for t in rpc("tools/list")["tools"]]
    print("tools:", ", ".join(tools))
    check("16 tools", len(tools) == 16, tools)

    st = tool("surpac_status")
    check("surpac_status", str(st.get("version", "")).startswith("Surpac 7.9") and st.get("pid") == int(os.environ["SURPAC_PID"]), st)
    r = tool("set_workdir", path=CARP)
    check("set_workdir", r.get("workdir", "").lower().replace("\\", "/") == CARP.lower().replace("\\", "/"), r)

    v = tool("validate_drillhole_csv", collar_csv=str(DAT / "01_Collares_Pr.csv"),
             survey_csv=str(DAT / "02_Survey_pr.csv"), assay_csv=str(DAT / "03_Assays_pr.csv"))
    check("validacion", v.get("collar") == 266 and v.get("survey_sin_collar") == ["S-D19-190"], v)

    r = tool("import_drillholes", database="lp_e2e", collar_csv=str(DAT / "01_Collares_Pr.csv"),
             survey_csv=str(DAT / "02_Survey_pr.csv"), assay_csv=str(DAT / "03_Assays_pr.csv"), confirm=True)
    res = r.get("resumen", {})
    check("import_drillholes", res.get("collar", {}).get("filas") == 266 and res.get("survey", {}).get("filas") == 5619
          and res.get("assay", {}).get("filas") == 13703, r)
    check("sin errores de insercion", all(c["errores"] == 0 for c in r.get("cargas", [])), r.get("cargas"))

    r = tool("db_create", name="lp_e2e")
    check("db_create pide confirm si existe", "__error__" in r and "confirm" in r["__error__"], r)

    for nombre, vista in (("e2e_plan", dict(view="zoomall")), ("e2e_3d", dict(view="zoomall", orbit_up=3, orbit_left=2))):
        tool("set_view", **vista)
        c = tool("capture", name=nombre)
        check("capture %s" % nombre, c.get("path") and Path(c["path"]).stat().st_size > 20000, c)

    r = tool("run_scl", script="file delete -force x.txt")
    check("run_scl pide confirm", "__error__" in r, r)
    r = tool("surpac_functions", query="composite downhole")
    check("surpac_functions", any(x["funcion"] == "COMPOSITE DOWNHOLE" for x in r.get("results", [])), r)
    r = tool("kb_search", query="display drillholes")
    check("kb_search", r.get("results"), r)
finally:
    p.stdin.close()
    p.wait(30)
print("\n%d fallos" % fallos)
sys.exit(1 if fallos else 0)
