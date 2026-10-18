"""Base de sondajes de Surpac creada, cargada y dibujada por Surpac (SCL).

- Crear: SclFunction "DHL DATABASE DEFINITION" con los formularios frm10010 / frm10011 / frm10020 / frm10021 /
  frmcreateDatabase. Sintaxis obtenida grabando un macro en Surpac 2026 (KB_Surpac/macro_grabado_*.tcl).
- Cargar: el TCL corre dentro de Surpac, lee los CSV y hace SclInsert fila por fila (motor de base de Surpac).
- Estilos: filas en la tabla "styles" (rangos numericos de au) para colorear trazas.
- Dibujar: DISPLAY DRILLHOLES DOCKABLE + GET DATABASE HANDLE + DRILLHOLE ATTRIBUTES/COLLARS/LABELS... (grabado).
"""

# ---------------------------------------------------------------- mapeo CSV -> campos Surpac
# (campo, columna_csv | indice | None, conversion)  conversion: txt | num | constante
COLLAR_MAP = [
    ("hole_id", "BHID", "txt"), ("y", "YCOLLAR", "num"), ("x", "XCOLLAR", "num"), ("z", "ZCOLLAR", "num"),
    ("max_depth", "LENGTH", "num"), ("hole_path", None, "=CURVED"),
    ("hole_type", "HOLE_TYPE", "txt"), ("hole_size", "HOLE_SIZE", "txt"), ("target", "TARGET", "txt"),
    ("project", "PROJECT NUMBER", "txt"), ("company", "COMPANY", "txt"), ("start_date", "START_DATE", "txt"),
    ("bus_unit", "original_business_unit", "txt"), ("coord_type", "COORD_TYPE", "txt"),
    ("year", 13, "num"),  # columna "año" en latin-1: por posicion
]
SURVEY_MAP = [("hole_id", "BHID", "txt"), ("depth", "AT", "num"), ("dip", "DIP", "num"), ("azimuth", "BRG", "num")]
ASSAY_MAP = [
    ("hole_id", "BHID", "txt"), ("samp_id", "SAMPLE_NUMBER", "txt"), ("depth_from", "FROM", "num"),
    ("depth_to", "TO", "num"), ("length", "LENGTH", "num"), ("au", "AU_PPM", "num"), ("ag", "AG_PPM", "num"),
    ("target", "TARGET", "txt"), ("bus_unit", "original_business_unit", "txt"), ("hole_size", "HOLE_SIZE", "txt"),
]

# campos opcionales: (nombre, tipo, largo, decimales, minimo, maximo)
COLLAR_OPC = [("hole_type", "character", 12, None, None, None), ("hole_size", "character", 12, None, None, None),
              ("target", "character", 12, None, None, None), ("project", "character", 10, None, None, None),
              ("company", "character", 15, None, None, None), ("start_date", "character", 10, None, None, None),
              ("bus_unit", "character", 12, None, None, None), ("coord_type", "character", 8, None, None, None),
              ("year", "real", 6, 0, 1900, 2100)]
ASSAY_OPC = [("length", "real", 8, 2, 0, 999), ("au", "real", 12, 4, 0, 99999), ("ag", "real", 12, 3, 0, 99999),
             ("target", "character", 12, None, None, None), ("bus_unit", "character", 12, None, None, None),
             ("hole_size", "character", 12, None, None, None)]

# leyes de Au (ppm) para colorear trazas: (desde, hasta, color)
AU_ESTILOS = [("0", "0.1", "blue"), ("0.1", "0.3", "green"), ("0.3", "1", "yellow"), ("1", "3", "orange"),
              ("3", "100000", "red")]


# handle de la base ACTIVA (sclDatabases puede tener otras abiertas por SclOpenDatabase)
TCL_DB = r"""
set __act [file rootname [file tail [SclGetActiveDatabase]]]
set __db ""
for {set __i 0} {$__i < [sclDatabases SclCountItems]} {incr __i} {
  sclDatabases SclGetItem __d $__i
  if {[string equal -nocase [$__d SclGetId] $__act]} { set __db $__d }
}
if {$__db eq ""} { error "no hay base activa conectada" }
"""

TCL_CERRAR_TODO = r"""
while {[sclDatabases SclCountItems] > 0} { sclDatabases SclGetItem __d 0; if {[catch {SclCloseDatabase __d}]} break }
SclFunction "GEOLOGY DATABASE DISCONNECT" {}
"""


def _q(v):
    return "null" if v is None else '"%s"' % v


def _opc(n, campos):
    if not campos:
        campos = [("", "character", 10, None, None, None)]
    filas = []
    for nombre, tipo, largo, dec, lo, hi in campos:
        es_txt = tipo == "character"
        filas.append("""        {
          opt_field_for_table%(n)d="%(nombre)s"
          opt_type_for_table%(n)d="%(tipo)s"
          opt_nulls_for_table%(n)d="Y"
          opt_length_for_table%(n)d="%(largo)s"
          opt_decimals_for_table%(n)d=%(dec)s
          opt_case_for_table%(n)d=%(case)s
          opt_lo_bound_for_table%(n)d=%(lo)s
          opt_hi_bound_for_table%(n)d=%(hi)s
          valid_entries_for_table%(n)d=%(ve)s
          phys_or_virt_for_table%(n)d="physical"
          reference_field_for_table%(n)d=null
        }""" % {"n": n, "nombre": nombre, "tipo": tipo, "largo": largo, "dec": _q(dec),
                "case": '"mixed"' if es_txt else "null", "lo": _q(lo), "hi": _q(hi),
                "ve": '""' if es_txt else "null"})
    return "      opt_fields%d={\n%s\n      }" % (n, "\n".join(filas))


def _mand(n, filas):
    cab = " ".join("mand_%s_for_table%d" % (k, n) for k in ("nulls", "index", "length", "decimals", "lo_bound",
                                                           "hi_bound"))
    cuerpo = "\n".join("        { %s }" % " ".join(_q(v) for v in f) for f in filas)
    return "      mand_fields%d=table { %s } {\n%s\n      }" % (n, cab, cuerpo)


# filas obligatorias tal como las propone Surpac 2026 (ajustadas a coordenadas UTM y profundidades de este proyecto)
_MAND = {
    1: [(None, None, 20, None, None, None), ("N", None, 11, 3, -999999, 9999999), ("N", None, 11, 3, -999999, 9999999),
        ("N", None, 11, 3, -999999, 9999999), ("N", None, 11, 3, 0, 9999), ("Y", None, 8, None, None, None)],
    2: [(None, None, 20, None, None, None), (None, None, 7, 2, 0, 9999), ("N", None, 11, 3, -999999, 9999999),
        ("N", None, 11, 3, -999999, 9999999), ("N", None, 11, 3, -999999, 9999999), ("N", None, 6, 2, -90, 90),
        ("N", None, 6, 2, 0, 360)],
    3: [(None, None, 50, None, None, None), (None, None, 50, None, None, None), (None, None, 6, None, None, None),
        ("N", None, 8, 2, -999999, 9999999), ("Y", None, 32, None, None, None)],
    4: [("N", None, 50, None, None, None), ("N", None, 50, None, None, None), ("N", None, 1, None, None, None),
        ("Y", None, 20, None, None, None), ("Y", None, 23, None, None, None), ("Y", None, 23, None, None, None),
        ("N", None, 32, None, None, None), ("N", None, 32, None, None, None), ("N", None, 5, None, None, None),
        ("N", None, 16, None, None, None), ("N", None, 32, None, None, None), ("N", None, 32, None, None, None),
        ("N", None, 4, None, 1, 9), ("N", None, 16, None, None, None), ("N", None, 4, 2, 0.01, 9)],
    5: [(None, None, 20, None, None, None), ("Y", "none", 15, None, None, None), (None, None, 7, 2, 0, 9999),
        ("N", None, 11, 3, -999999, 9999999), ("N", None, 11, 3, -999999, 9999999),
        ("N", None, 11, 3, -999999, 9999999), (None, None, 7, 2, 0, 9999), ("N", None, 11, 3, -999999, 9999999),
        ("N", None, 11, 3, -999999, 9999999), ("N", None, 11, 3, -999999, 9999999)],
}


def tcl_crear(nombre, tipo="access", tabla_muestras="assay"):
    """SclFunction que crea la base (definicion .ddb + archivo Access) en el directorio de trabajo de Surpac.
    Tablas: 1 collar, 2 survey, 3 translation, 4 styles, 5 <tabla_muestras> (interval)."""
    partes = []
    for n in range(1, 6):
        partes.append(_mand(n, _MAND[n]))
        partes.append(_opc(n, {1: COLLAR_OPC, 5: ASSAY_OPC}.get(n, [])))
    return """SclFunction "DHL DATABASE DEFINITION" {
  frm10010={ { dbname="%(nombre)s" } }
  frm10011={ { _action="apply" } }
  frm10020={ { dbtyp="%(tipo)s" xyzcal="CALCULATED" } }
  frm10021={ { scroll_1={ { table_name="%(tm)s" table_type="interval" time_dependent="N" } } } }
  frmcreateDatabase={
    {
%(partes)s
    }
  }
}""" % {"nombre": nombre, "tipo": tipo, "tm": tabla_muestras, "partes": "\n".join(partes)}


def tcl_conectar(nombre):
    """Conecta una base existente (abre su .ddb) con la funcion de menu; queda como base activa."""
    return 'SclFunction "DHL DATABASE DEFINITION" { frm10010={ { dbname="%s" } } }' % nombre


TCL_DESCONECTAR = 'SclFunction "GEOLOGY DATABASE DISCONNECT" {}'


def _tcl_str(s):
    return "{" + str(s).replace("\\", "/") + "}"


def tcl_cargar(tabla, csv_path, mapeo, encoding="iso8859-1", omitir_hole_ids=()):
    """TCL que corre DENTRO de Surpac: lee el CSV y hace SclInsert fila por fila en la base activa.
    Devuelve la lista: insertadas omitidas errores primer_error."""
    m = " ".join("{%s %s %s}" % (c, _tcl_str("" if col is None else col), conv) for c, col, conv in mapeo)
    return r"""
set __f [open %(csv)s r]
fconfigure $__f -encoding %(enc)s
set __hdr [split [string trimright [gets $__f] ",\r\n"] ","]
set __map {%(map)s}
set __omit [list %(omit)s]
%(db)s
set __n 0; set __om 0; set __err 0; set __primer ""
while {[gets $__f __ln] >= 0} {
  set __ln [string trimright $__ln "\r"]
  if {$__ln eq ""} continue
  set __v [split $__ln ","]
  set __hid [lindex $__v 0]
  if {[lsearch -exact $__omit $__hid] >= 0} { incr __om; continue }
  if {[catch {
    $__db SclInsert __ins %(tabla)s
    foreach __m $__map {
      lassign $__m __campo __col __conv
      if {[string index $__conv 0] eq "="} { $__ins SclSetValueByName $__campo [string range $__conv 1 end]; continue }
      if {[string is integer -strict $__col]} { set __i $__col } else { set __i [lsearch -exact $__hdr $__col] }
      set __x [string trim [lindex $__v $__i]]
      if {$__x eq ""} continue
      $__ins SclSetValueByName $__campo $__x
    }
    $__ins SclProcess
    SclDestroy __ins
  } __e]} {
    incr __err
    if {$__primer eq ""} { set __primer "$__hid: $__e" }
    catch {SclDestroy __ins}
  } else { incr __n }
}
close $__f
set __res [list $__n $__om $__err $__primer]
""" % {"csv": _tcl_str(csv_path), "enc": encoding, "map": m, "tabla": tabla, "db": TCL_DB,
       "omit": " ".join(_tcl_str(h) for h in omitir_hole_ids)}


def tcl_estilos(tabla="assay", campo="au", rangos=AU_ESTILOS):
    filas = []
    for i, (de, a, color) in enumerate(rangos, 1):
        filas.append("""  $__db SclInsert __ins styles
  foreach {k v} {table_name %(t)s field_name %(c)s style_type N code r%(i)d from_value %(de)s to_value %(a)s
                 graphics_colour {%(col)s} plotting_colour {%(col)s} graphics_pattern solid plotting_pattern solid
                 line_colour {%(col)s} line_style solid line_weight 2 marker_style + marker_size 1} {
    $__ins SclSetValueByName $k $v
  }
  $__ins SclProcess; SclDestroy __ins""" % {"t": tabla, "c": campo, "i": i, "de": de, "a": a, "col": color})
    return TCL_DB + "\n".join(filas) + "\nset __r %d" % len(rangos)


TCL_CONTAR = TCL_DB + r"""
set __out {}
foreach __t {%s} {
  $__db SclQuery __q $__t
  $__q SclQueryColumn hole_id
  $__q SclProcess
  $__q SclGetIterator __it
  set __n 0; set __h [dict create]
  while {[$__it SclIterateNext __row]} { incr __n; dict set __h [$__row SclGetValueByName hole_id] 1 }
  SclDestroy __q
  lappend __out $__t $__n [dict size $__h]
}
set __out
"""


def tcl_mostrar(nombre, tabla="assay", campo="au", etiqueta_collar="hole_id", etiqueta_muestra=None,
                color="forest green", rescale=True, label_size=1.0):
    """Secuencia grabada de Display Drillholes (panel acoplable) para dibujar todos los sondajes."""
    lab_n = 1 if etiqueta_muestra else 0
    lab = ""
    if etiqueta_muestra:
        lab = """  tbl={ "%s" } fld={ "%s" } position={ "right" } offset={ "1.0" } decimals={ "2" } use_styles={ "true" }
  colour={ "" } font_style={ "Default" } font_size={ "1.0" } font_units={ "oru" } alignment={ "left" }
  combine={ "true" } minValue={ "" } maxValue={ "" } selectable={ "true" }""" % (tabla, etiqueta_muestra)
    return """SclFunction "DISPLAY DRILLHOLES DOCKABLE" {}
SclFunction "GET DATABASE HANDLE" {
  sessionType="GeologyDatabase" DatabaseHandle="GEOLOGY" DatabaseType="drillholes" DatabaseName="%(nombre)s"
  DatabaseEditable=true result=1
}
SclFunction "DRILLHOLE ATTRIBUTES" {
  trace_colour="%(color)s" trace_thickness="2" table="%(tabla)s" field="%(campo)s" tick_mark_weight="1"
  rescale="%(rescale)s" text_performance="true" cylinder_style="no cylinders" cylinder_radius="1"
  cylinder_maximum="50" show_collars="true"
}
SclFunction "DRILLHOLE COLLARS" {
  show_collars="true" collar_marker="(+)" collar_marker_size="0.5" position="along path" collar_offset="0"
  fld={ "%(ec)s" } decimals={ "-1" } font_style={ "Default" } font_size={ "%(fs)s" } font_units={ "oru" }
  label_position={ "collar" } num_rows="%(ncol)d"
}
SclFunction "DRILLHOLE GEOLOGY" { num_rows="0" }
SclFunction "DRILLHOLE LABELS" {
  tick_length="1"
%(lab)s
  num_rows="%(nlab)d"
}
SclFunction "DRILLHOLE GRAPHS" { num_rows="0" }
SclFunction "DRILLHOLE DEPTH MARKERS" {
  position="left" offset="5" decimals="2" use_styles="false" colour="" font_style="Default" font_size="1"
  font_units="oru" alignment="right" major="10" minor="0" display="false" major_length="3" minor_length="1"
}
SclFunction "DRILLHOLE APPARENT DIP MARKERS" { num_rows="0" }
SclFunction "DRILLHOLE DOCKABLE CLOSE" {}
""" % {"nombre": nombre, "color": color, "tabla": tabla, "campo": campo, "rescale": "true" if rescale else "false",
       "ec": etiqueta_collar or "", "fs": label_size, "ncol": 1 if etiqueta_collar else 0, "lab": lab, "nlab": lab_n}
