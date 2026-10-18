# 02 · Base de sondajes: crear, cargar, estilos y mostrar (todo por Surpac)

## 1. Crear la base — `DHL DATABASE DEFINITION` (sintaxis grabada)

Formularios en orden: `frm10010` (dbname) → `frm10011` (`_action="apply"`, confirmar nueva) → `frm10020` (`dbtyp="access"`, `xyzcal="CALCULATED"`) → `frm10021` (`scroll_1={ {table_name="assay" table_type="interval" time_dependent="N"} }`) → `frmcreateDatabase`.

`frmcreateDatabase` lleva, por tabla N (1 collar, 2 survey, 3 translation, 4 styles, 5 assay):
- `mand_fieldsN=table { mand_nulls_for_tableN mand_index_for_tableN mand_length_for_tableN mand_decimals_for_tableN mand_lo_bound_for_tableN mand_hi_bound_for_tableN } { {fila} ... }` — una fila por campo obligatorio, en el orden de Surpac.
- `opt_fieldsN={ { opt_field_for_tableN="au" opt_type_for_tableN="real" ... } ... }` — campos opcionales.

Generado por `sondajes.tcl_crear()`. Resultado: `<nombre>.ddb` (definición) + `<nombre>.accdb` en la carpeta de trabajo.

Antes de crear o conectar: cerrar los handles abiertos con `SclOpenDatabase` y desconectar (`TCL_CERRAR_TODO`); si hay una base conectada, el formulario de selección no aparece.

Lo que **no** funciona: escribir el `.ddb` a mano y conectar ("Cannot connect database"), o crear el `.mdb` vacío (Surpac conecta pero no crea las tablas: "Mandatory table survey not found").

## 2. Cargar — `SclInsert` desde TCL dentro de Surpac

`sondajes.tcl_cargar()` lee el CSV con TCL (`fconfigure -encoding iso8859-1` para el collar con "año") y por fila: `$db SclInsert ins tabla` → `SclSetValueByName campo valor` → `SclProcess`. Valores vacíos = NULL.
- El handle debe ser el de la **base activa** (`SclGetActiveDatabase`); `sclDatabases SclGetItem 0` puede ser otra.
- Velocidad: ~450 filas/s (13 703 assays en ~30 s).
- Se omiten surveys sin collar (`S-D19-190`, 2 filas).

Mapeo de este proyecto (`01_Collares_Pr.csv`, `02_Survey_pr.csv`, `03_Assays_pr.csv`):

| Surpac | CSV |
|---|---|
| collar: hole_id, x, y, z, max_depth | BHID, XCOLLAR, YCOLLAR, ZCOLLAR, LENGTH; hole_path = CURVED |
| collar opcionales | HOLE_TYPE, HOLE_SIZE, TARGET, PROJECT NUMBER, COMPANY, START_DATE, original_business_unit (bus_unit), COORD_TYPE, año (year) |
| survey: hole_id, depth, azimuth, dip | BHID, AT, BRG, DIP (dip negativo = hacia abajo, convención Surpac) |
| assay: hole_id, samp_id, depth_from, depth_to | BHID, SAMPLE_NUMBER, FROM, TO |
| assay opcionales | LENGTH, AU_PPM (au), AG_PPM (ag), TARGET, bus_unit, HOLE_SIZE |

## 3. Estilos de Au

Filas en la tabla `styles` (`style_type="N"`, `from_value`/`to_value`, colores): <0,1 azul; 0,1–0,3 verde; 0,3–1 amarillo; 1–3 naranja; >3 ppm rojo.

## 4. Mostrar — Display Drillholes (sintaxis grabada)

`DISPLAY DRILLHOLES DOCKABLE` → `GET DATABASE HANDLE` → `DRILLHOLE ATTRIBUTES` (tabla/campo de color, `rescale`) → `DRILLHOLE COLLARS` (etiqueta `hole_id`, `font_size` en metros) → `DRILLHOLE GEOLOGY/LABELS/GRAPHS/DEPTH MARKERS/APPARENT DIP MARKERS` → `DRILLHOLE DOCKABLE CLOSE`. Generado por `sondajes.tcl_mostrar()`.

`DISPLAY DRILLHOLES` (no acoplable) con `{}` devuelve 0 y no dibuja nada.

## 5. Vistas

`SclViewport getActive` y `SclViewport <plan|section|longSection|zoomAll|resetView|orbitUp|orbitDown|orbitLeft|orbitRight|zoomIn|zoomOut> $vp`. Incremento de rotación: 10°; zoom: ×2. Vista 3D clara: `zoomAll` + 6 × `orbitDown` + 3 × `orbitLeft`.
