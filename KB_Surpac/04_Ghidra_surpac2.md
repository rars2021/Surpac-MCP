# 04 · Ghidra sobre surpac2.exe (servidor de control remoto)

## Cómo se corre

```
analyzeHeadless _decomp\ghidra_proj SURPAC -import "...\x64\bin\surpac2.exe" -max-cpu 6 ^
  -scriptPath scripts\ghidra -postScript DecompRefsCadena.java _decomp\ghidra_exports\surpac2_remoto.c ^
  RCTL TCLSCRIPTBEGIN TCLARGSBEGIN GemcomSharedMemory
```

`DecompRefsCadena.java` decompila todas las funciones que referencian cadenas que cumplan alguno de los patrones (se unen con `|`; en un `.bat` no se puede pasar `|` en un solo argumento). Log: `_decomp\ghidra_surpac2.log`.

Tamaño: 121 MB, sin PDB. El análisis automático completo toma horas (más de 80 min de CPU solo en la primera fase).

## Lo que ya se sabe sin el decompilado (verificado en vivo)

| Dato | Valor | Fuente |
|---|---|---|
| Cadenas del protocolo | `RCTL`, `TCLSCRIPTBEGIN`, `TCLARGSBEGIN`, `TCLARGSEND`, `GemcomSharedMemory`, `GemcomSharedMemoryDSCheck` | `scripts\cadenas.py` |
| Memoria compartida | `GemcomSharedMemory<pid>`, 4096 bytes; bloque id 1 = 88 bytes con enteros de 4 bytes | volcado en vivo (`investigacion\pruebas\rctl.py`) |
| Terminador del script | `TCLSCRIPTEND\n` (sin `\n` final no responde; cerrar la escritura tampoco) | pruebas |
| Respuesta | `TCLRESULTBEGIN\n<valor>TCLRESULTEND\n` | pruebas |
| Ejecución | escribe `%TEMP%\<pid><seq>.tcl` y lo corre como macro | archivos en `%TEMP%`, mensaje "Cannot open macro …" |
| Errores | un error TCL no capturado abre un diálogo modal y bloquea las siguientes peticiones | pruebas |
| Scripts internos | compilados con `tbcload` (namespace `::tbcload`), p. ej. `scripts/drawholes.tcl` | `info`, cadenas del exe |

## Pendiente del decompilado

Cuando termine `_decomp\ghidra_exports\surpac2_remoto.c`, documentar aquí: la función que acepta conexiones y lee el mensaje, cómo arma el nombre del archivo temporal (secuencia `aaa`, `baa`…) y cómo se elige el puerto.
