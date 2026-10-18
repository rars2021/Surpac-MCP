# 03 · Cómo ampliar el Surpac MCP con funciones nuevas

## 1. Catálogos disponibles (`scripts\catalogos.py` → `_inventario\`)

| Archivo | Contenido |
|---|---|
| `funciones.json` / `.csv` | 1077 funciones del Function Chooser (nombre para `SclFunction`), título, ruta de menú (1003 con menú) y páginas del manual |
| `formularios.json` | 905 formularios clásicos `share\hmf\frm*.def`: id `frmNNNNN`, título, campos, valores permitidos, defaults y bloques repetibles |
| `scl_comandos.json` | 190 comandos `Scl*` con su página del manual y sinopsis |
| `refman_txt\` | Manual completo en texto (`scripts\refman_txt.py`) |

Tool `surpac_functions(query)` busca en `funciones.json`; `kb_search` / `kb_read` leen el manual.

## 2. Receta para una función nueva

1. **Ubicar la función**: `surpac_functions("composite downhole")` → nombre exacto (`COMPOSITE DOWNHOLE`), menú y página del manual.
2. **Ver si hay comando SCL directo** (`scl_comandos.json`): consultas e inserciones de base, geometría, viewport… no necesitan formularios.
3. **Si usa formularios: grabar un macro** en una Surpac **de pruebas** (`investigacion\pruebas\lanzar.py`, nunca en la del usuario):
   - en la línea de comandos de Surpac: `MACRO RECORD START` → nombre `.tcl` → ejecutar la función desde el menú con los valores deseados → `MACRO RECORD END`.
   - el `.tcl` trae la sintaxis exacta: `frmNNNNN={ { campo="valor" } }`, bloques repetibles `scroll_1={ {...} }` o `nombre=table { cols } { {fila} }`, y para formularios Guido nombres propios (`DRILLHOLE ATTRIBUTES {...}`).
   - No se puede grabar desde el canal remoto ("Cannot record while playing macros"): hace falta la GUI (computer use solo con permiso del usuario en ese turno).
   - Alternativa sin mouse para capturar un formulario: pedirlo con `_action="display"` en un hilo, capturar con `PrintWindow` y cerrarlo con `WM_CLOSE` (`investigacion\pruebas\t06_capturar_formularios.py`).
4. **Plantilla TCL** en un módulo de `surpac-mcp\server\` (como `sondajes.py`), parametrizando los valores.
5. **Tool** en `server.py` (`@tool` lectura, `@tool_rw` escritura; pedir `confirm=true` si sobrescribe/borra).
6. **Probar** en la Surpac de pruebas: `SURPAC_PID=<pid> .venv\Scripts\python.exe surpac-mcp\tests\test_mcp_e2e.py` y agregar el caso al e2e.
7. **Documentar** en `KB_Surpac` + fila en `00_INDICE.md`.

## 3. Reglas que evitan bloqueos

- Siempre `Surpac.run()` (envuelve en `catch`). Un error TCL suelto abre un diálogo modal y deja colgado el canal.
- `SclFunction` con formularios incompletos no muestra el formulario: aplica defaults y devuelve -1 en silencio; leer la ventana de mensajes con una captura para ver el motivo.
- Con una base conectada, `DHL DATABASE DEFINITION` no muestra el formulario de selección: cerrar antes (`TCL_CERRAR_TODO`).
- Usar el handle de la **base activa** (`TCL_DB`), no `sclDatabases SclGetItem 0`.
- Capturas: `capture(area="grafico")` recorta al viewport (marco verde).

## 4. Candidatas para próximas versiones

| Necesidad | Función(es) de Surpac | Notas |
|---|---|---|
| Compositos | `COMPOSITE DOWNHOLE`, `COMPOSITE BY GEOLOGY`, `CREATE COMPOSITE` | Grabar macro; resultado en tabla o archivo de cadenas |
| Reporte de base | `DATABASE SUMMARY`, `TABLE STATISTICS`, `COLLAR SUMMARY`, `AUDIT DATABASE` | Salida en ventana/archivo |
| Secciones | `DEFINE SECTION`, `VIEWING PLANES FORWARD/BACKWARD`, `EXTRACT SECTIONS FOR PLOT` | Para capturas por sección |
| Muestras a archivo | `EXTRACT SAMPLE DATA` | Cadenas `.str` con leyes |
| Estilos | `EDIT DRILLHOLE STYLES` o filas en `styles` (ya hecho por SCL) | |
| Geoestadística | menú Block model / Geostatistics (`surpac_functions("variogram")`) | Fuera del alcance actual |
