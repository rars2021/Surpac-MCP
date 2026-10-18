# 01 · Control remoto de Surpac 2026 por TCL (canal del MCP)

Verificado el 2026-10-13 con GEOVIA Surpac 2026 (7.9.41892, `C:\Program Files\GEOVIA\Surpac\79_x64\x64\bin\surpac2.exe`).

## 1. Descubrimiento

- El manual (`share\refman\english\Content\Surpac\scl\remoteControl_guide.htm`, texto en `_inventario\refman_txt`) documenta el control por sockets. Las cadenas `RCTL`, `TCLSCRIPTBEGIN`, `TCLARGSBEGIN`, `GemcomSharedMemory` siguen en `surpac2.exe` 2026.
- **Puerto:** memoria compartida `GemcomSharedMemory<pid>` (4096 bytes). Bloque id=1 con **enteros de 4 bytes** (el manual dice 8):

| Offset | Tipo | Valor |
|---|---|---|
| 0 | int32 | tamaño del bloque (88) |
| 4 | int32 | id (1) |
| 8 | char[64] | "Surpac" |
| 72 | int32 ×3 | versión 7, 9, 0 |
| 84 | int32 | puerto TCP |

- `SclGetServerPort` devuelve el mismo puerto desde TCL.

## 2. Protocolo

Una conexión por script:

```
-> RCTL\nTCLSCRIPTBEGIN\n<script> TCLSCRIPTEND\n          (el \n final es obligatorio; no cerrar el socket)
-> RCTL\nTCLARGSBEGIN\n<args> TCLARGSEND\nTCLSCRIPTBEGIN\n<script> TCLSCRIPTEND\n
<- TCLRESULTBEGIN\n<último valor asignado>TCLRESULTEND\n
```

Surpac guarda el script en `%TEMP%\<pid><seq>.tcl` y lo corre como macro (por eso `MACRO RECORD START` falla con "Cannot record while playing macros").

## 3. Trampas

- **Un error TCL sin capturar abre un diálogo modal "Error" que bloquea Surpac** y deja colgadas las siguientes peticiones. `surpac_client.Surpac.run()` envuelve todo en `catch` y devuelve el error como dato. Si quedó un diálogo: capturarlo y cerrarlo con `WM_CLOSE`.
- Las respuestas se alinean mal si hubo peticiones colgadas: reiniciar esa Surpac.
- `SclFunction` devuelve 0 (`SCL_OK`) o -1 (`SCL_ERROR`); con parámetros de formulario faltantes **no** muestra el formulario: aplica valores por defecto y suele fallar en silencio. El motivo aparece en la ventana de mensajes (leerla con una captura).
- Los scripts internos de Surpac (`scripts/drawholes.tcl`…) están compilados con `tbcload` dentro del exe: la sintaxis de sus formularios se obtiene **grabando un macro** (Customise > Macro > Record, o `MACRO RECORD START` en la línea de comandos). Ver `macro_grabado_crear_db_y_display.tcl`.
- `PrintWindow(PW_RENDERFULLCONTENT)` sí captura el área OpenGL de Surpac; no hace falta traer la ventana al frente.

## 4. Lanzar Surpac

`surpac2.exe <macro.tcl> [args]` corre un macro al arrancar (la carpeta de trabajo pasa a ser la del macro). Con `STARTUPINFO.wShowWindow=SW_SHOWMINNOACTIVE` no roba el foco.
