"""Cliente del control remoto de GEOVIA Surpac 2026 (TCL por TCP).

Descubrimiento: Surpac crea la memoria compartida "GemcomSharedMemory<pid>" con un bloque id=1:
    int32 size(=88), int32 id(=1), char producto[64] ("Surpac"), int32 major, minor, maint, port
(el manual dice enteros de 8 bytes; en 2026 son de 4). Ver KB_Surpac/02.

Protocolo (una conexion = un script):
    -> "RCTL\\nTCLSCRIPTBEGIN\\n<script> TCLSCRIPTEND\\n"          (el "\\n" final es obligatorio)
    -> "RCTL\\nTCLARGSBEGIN\\n<args> TCLARGSEND\\nTCLSCRIPTBEGIN\\n..."  (con argumentos)
    <- "TCLRESULTBEGIN\\n<ultimo valor asignado>TCLRESULTEND\\n"
Surpac guarda el script en %TEMP%\\<pid><seq>.tcl y lo corre como macro. Un error TCL sin capturar abre un dialogo
modal "Error" que bloquea Surpac: por eso run() envuelve todo en catch y devuelve el error como dato.
"""
import ctypes
import socket
import struct
import subprocess
import time
from ctypes import wintypes

_k = ctypes.windll.kernel32
_k.OpenFileMappingW.restype = wintypes.HANDLE
_k.MapViewOfFile.restype = ctypes.c_void_p
_k.MapViewOfFile.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
_SEP = "\x1f"  # separador de campos en la respuesta envuelta


class SurpacError(RuntimeError):
    pass


def info(pid):
    """Bloque de producto de la memoria compartida de un proceso Surpac, o None."""
    h = _k.OpenFileMappingW(0x0004, False, "GemcomSharedMemory%d" % pid)
    if not h:
        return None
    a = _k.MapViewOfFile(h, 0x0004, 0, 0, 0)
    try:
        off = 0
        while off + 8 <= 4096:
            size, bid = struct.unpack("<ii", ctypes.string_at(a + off, 8))
            if size <= 0:
                return None
            if bid == 1:
                blk = ctypes.string_at(a + off, size)
                mj, mn, mt, port = struct.unpack("<iiii", blk[72:88])
                return {"pid": pid, "producto": blk[8:72].split(b"\x00")[0].decode(),
                        "version": "%d.%d.%d" % (mj, mn, mt), "port": port}
            off += size
    finally:
        _k.UnmapViewOfFile(ctypes.c_void_p(a))
        _k.CloseHandle(h)


def instancias():
    """Procesos surpac2.exe vivos con su puerto de control remoto y titulo de ventana."""
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq surpac2.exe", "/FO", "CSV", "/NH"], capture_output=True,
                         text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    res = []
    for ln in out.splitlines():
        partes = [p.strip('"') for p in ln.split('","')]
        if len(partes) > 1 and partes[1].isdigit():
            i = info(int(partes[1]))
            if i:
                res.append(i)
    return res


class Surpac:
    def __init__(self, pid=None, port=None, timeout=600):
        if port is None:
            vivas = instancias()
            if pid:
                vivas = [i for i in vivas if i["pid"] == pid]
            if not vivas:
                raise SurpacError("no hay una sesion de Surpac abierta (o no publico su puerto de control remoto)")
            pid, port = vivas[-1]["pid"], vivas[-1]["port"]
        self.pid, self.port, self.timeout = pid, port, timeout

    def crudo(self, script, args=None, timeout=None):
        """Envia un script tal cual y devuelve el texto entre TCLRESULTBEGIN/END."""
        if "TCLSCRIPTEND" in script:
            raise ValueError("el script no puede contener TCLSCRIPTEND")
        msg = "RCTL\n"
        if args is not None:
            msg += "TCLARGSBEGIN\n%s TCLARGSEND\n" % args
        msg += "TCLSCRIPTBEGIN\n%s TCLSCRIPTEND\n" % script
        s = socket.create_connection(("127.0.0.1", self.port), timeout=timeout or self.timeout)
        try:
            s.sendall(msg.encode("utf-8"))
            buf = b""
            while b"TCLRESULTEND" not in buf:
                d = s.recv(1 << 16)
                if not d:
                    break
                buf += d
        except socket.timeout:
            raise SurpacError("Surpac no respondio en %s s (puede haber un formulario o dialogo abierto)"
                              % (timeout or self.timeout))
        finally:
            s.close()
        txt = buf.decode("utf-8", errors="replace")
        i, j = txt.find("TCLRESULTBEGIN\n"), txt.rfind("TCLRESULTEND")
        if i < 0 or j < 0:
            raise SurpacError("respuesta inesperada: %r" % txt[:200])
        return txt[i + len("TCLRESULTBEGIN\n"):j]

    def run(self, script, timeout=None):
        """Ejecuta TCL/SCL dentro de catch. Devuelve el resultado; lanza SurpacError con el mensaje TCL."""
        envuelto = ("set __mcp_code [catch {\n%s\n} __mcp_res]\n"
                    "set __mcp_out \"$__mcp_code%s$__mcp_res\"" % (script, _SEP))
        r = self.crudo(envuelto, timeout=timeout)
        code, _, res = r.partition(_SEP)
        if code.strip() not in ("0", "2"):  # 2 = return
            raise SurpacError(res.strip() or "error TCL (codigo %s)" % code)
        return res

    def ping(self):
        t = time.time()
        v = self.run("SclVersionId")
        return {"pid": self.pid, "port": self.port, "version": v, "ms": round((time.time() - t) * 1000)}
