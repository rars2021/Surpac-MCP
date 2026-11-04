# Surpac MCP

Servidor MCP para que un LLM opere **GEOVIA Surpac 2026** (7.9, `C:\Program Files\GEOVIA\Surpac\79_x64\x64\bin\surpac2.exe`). Alcance actual: **ingresar datos de sondajes (collar, survey, assay) y mostrarlos**. Pensado para ampliarse (ver `KB_Surpac\03`). Proyectos hermanos: `C:\Dev-Rars\softmin\spss-mcp`, `C:\Dev-Rars\softmin\mineplan-mcp`.

## Uso

Abrir Claude Code en esta carpeta y aprobar el servidor `surpac` (`.mcp.json`). Surpac debe estar abierto (el MCP usa la sesión más reciente o la de `SURPAC_PID`).

## Carpetas

| Ruta | Contenido |
|---|---|
| `surpac-mcp\server\` | `server.py` (MCP), `surpac_client.py` (canal TCL remoto), `sondajes.py` (TCL de crear/cargar/estilos/mostrar), `captura.py` |
| `surpac-mcp\tests\test_mcp_e2e.py` | Prueba MCP completa contra una Surpac de **pruebas** (`SURPAC_PID`) — 12/12 |
| `KB_Surpac\` | Hallazgos (01 canal, 02 base de sondajes, 03 cómo ampliar, 04 Ghidra) + macro grabado |
| `_inventario\` | `refman_txt\` (manual en texto), `funciones.json/.csv`, `formularios.json`, `scl_comandos.json` |
| `_decomp\` | Proyecto Ghidra de `surpac2.exe` y exportes |
| `scripts\` | `refman_txt.py`, `catalogos.py`, `cadenas.py`, `ghidra\DecompRefsCadena.java` |
| `datos\` | Copia de los CSV del proyecto LP |
| `investigacion\pruebas\` | Experimentos t01–t06, `lanzar.py` (Surpac de pruebas sin foco), `rctl.py` |
| `_salidas\` | Capturas (`informe_parte2\`), e2e |

## Tools (16)

| Tool | Qué hace |
|---|---|
| `surpac_status` | Sesiones abiertas, versión, carpeta de trabajo, base activa |
| `set_workdir` | Cambia la carpeta de trabajo de Surpac |
| `run_scl` | TCL/SCL libre (en catch); borrar/exec exige `confirm` |
| `db_create` | Crea base de sondajes (DHL DATABASE DEFINITION, sintaxis grabada) |
| `db_connect` / `db_disconnect` | Conectar / desconectar |
| `db_summary` | Filas y sondajes por tabla (consulta Surpac) |
| `validate_drillhole_csv` | Huérfanos, duplicados, FROM≥TO, fuera de largo |
| `import_csv` | SclInsert de un CSV con mapeo campo→columna |
| `import_drillholes` | Flujo completo: validar, crear, cargar, estilos Au, dibujar |
| `display_drillholes` | Display Drillholes (color por campo, etiquetas) |
| `set_view` | plan / section / longsection / zoomall / reset + órbita y zoom |
| `capture` | Captura PrintWindow (ventana o solo gráfico) |
| `surpac_functions` | Busca en el catálogo de 1077 funciones |
| `kb_search` / `kb_read` | Manual oficial + KB |

## Reglas

- Todo script remoto va en `catch` (`Surpac.run`): un error sin capturar abre un diálogo modal que bloquea Surpac.
- Probar cosas nuevas en una Surpac **aparte**, no en la del usuario. Computer use solo con permiso explícito y en la de pruebas.
- Procesos con `CREATE_NO_WINDOW`; capturas con `PrintWindow` (sin foco).
- Decompilado y binarios: uso interno; no analizar licenciamiento.

## Estado (2026-10-13)

- 16 tools; e2e 12/12 en instancia de pruebas.
- Sesión del usuario: base `lp_sondajes` en `Downloads\Datos geoestadistica` (266 collares, 5619 surveys, 13 703 assays, 0 errores), dibujada con estilos de Au. Informe en `C:\Dev-Rars\softmin\Informes Geoestadistica`.
- Ghidra headless sobre `surpac2.exe` (121 MB): ver `KB_Surpac\04`.
