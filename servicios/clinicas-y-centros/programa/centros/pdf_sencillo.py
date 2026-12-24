"""Un PDF sencillo con la librería estándar: texto en Helvetica, líneas, y una imagen JPEG o PNG (B2, D-057).

Sin librería nueva. Usa las fuentes que todo lector de PDF trae (Helvetica y su negrita, codificación WinAnsi: el
alfabeto de Windows-1252, que cubre el español y el euro); lo que no entra se cambia por su letra sin adornos o por
«?». Los anchos son los de las métricas AFM de Adobe para esas fuentes. Las medidas van en puntos desde arriba a la
izquierda (A4: 595 × 842). No hace PDF/A ni PDF etiquetado: para quien usa un lector de pantalla,
mejor el documento de la pantalla.
"""

from __future__ import annotations

import struct
import unicodedata
import zlib

ANCHO, ALTO = 595.28, 841.89

# Anchos de los códigos 32 a 255 de WinAnsi en milésimas del tamaño (Helvetica.afm y Helvetica-Bold.afm de Adobe).
_NORMAL = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556,
    556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833,
    722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556,
    556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
    260, 334, 584, 0, 556, 0, 222, 556, 333, 1000, 556, 556, 333, 1000, 667, 333, 1000, 0, 611, 0, 0, 222, 222, 333,
    333, 350, 556, 1000, 333, 1000, 500, 333, 944, 0, 500, 667, 278, 333, 556, 556, 556, 556, 260, 556, 333, 737, 370,
    556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 556, 537, 278, 333, 333, 365, 556, 834, 834, 834, 611, 667, 667,
    667, 667, 667, 667, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722, 778, 778, 778, 778, 778, 584, 778,
    722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 500, 556, 556, 556, 556, 278, 278, 278, 278,
    556, 556, 556, 556, 556, 556, 556, 584, 611, 556, 556, 556, 556, 500, 556, 500]
_NEGRITA = [
    278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556,
    556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833,
    722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611,
    556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389,
    280, 389, 584, 0, 556, 0, 278, 556, 500, 1000, 556, 556, 333, 1000, 667, 333, 1000, 0, 611, 0, 0, 278, 278, 500,
    500, 350, 556, 1000, 333, 1000, 556, 333, 944, 0, 500, 667, 278, 333, 556, 556, 556, 556, 280, 556, 333, 737, 370,
    556, 584, 333, 737, 333, 400, 584, 333, 333, 333, 611, 556, 278, 333, 333, 365, 556, 834, 834, 834, 611, 722, 722,
    722, 722, 722, 722, 1000, 722, 667, 667, 667, 667, 278, 278, 278, 278, 722, 722, 778, 778, 778, 778, 778, 584, 778,
    722, 722, 722, 722, 667, 667, 611, 556, 556, 556, 556, 556, 556, 889, 556, 556, 556, 556, 556, 278, 278, 278, 278,
    611, 611, 611, 611, 611, 611, 611, 584, 611, 611, 611, 611, 611, 556, 611, 556]
_CAMBIOS = {"−": "-", "\u00a0": " ", "\u202f": " ", "→": "->", "≤": "<=", "≥": ">=", "✓": "", "⚠": "", "\t": " "}


def winansi(texto: str) -> bytes:
    """El texto en Windows-1252. Lo que no entra, sin sus adornos (ő → o) o, si tampoco, «?»."""
    salida = bytearray()
    for c in unicodedata.normalize("NFC", texto):
        c = _CAMBIOS.get(c, c)
        try:
            salida += c.encode("cp1252")
        except UnicodeEncodeError:
            salida += unicodedata.normalize("NFKD", c).encode("cp1252", "ignore") or b"?"
    return bytes(b for b in salida if b >= 32)


def ancho(texto: str, tamano: float, negrita: bool = False) -> float:
    tabla = _NEGRITA if negrita else _NORMAL
    return sum(tabla[b - 32] for b in winansi(texto)) * tamano / 1000


def partir(texto: str, tamano: float, maximo: float, negrita: bool = False) -> list[str]:
    """Líneas que caben en `maximo`. Una palabra más larga que la línea se corta."""
    lineas, actual = [], ""
    for palabra in texto.split():
        while ancho(palabra, tamano, negrita) > maximo:
            n = len(palabra) - 1
            while n > 1 and ancho(palabra[:n], tamano, negrita) > maximo:
                n -= 1
            if actual:
                lineas.append(actual)
                actual = ""
            lineas.append(palabra[:n])
            palabra = palabra[n:]
        junta = f"{actual} {palabra}" if actual else palabra
        if actual and ancho(junta, tamano, negrita) > maximo:
            lineas.append(actual)
            actual = palabra
        else:
            actual = junta
    return [*lineas, actual] if actual else lineas or [""]


def medidas_jpeg(datos: bytes) -> tuple[int, int, int]:
    """Ancho, alto y canales de un JPEG (marcador SOF). ValueError si no lo es."""
    if datos[:2] != b"\xff\xd8":
        raise ValueError("no es un JPEG")
    i = 2
    while i + 9 < len(datos):
        if datos[i] != 0xFF:
            raise ValueError("JPEG dañado")
        marca = datos[i + 1]
        if marca == 0xFF:  # relleno
            i += 1
            continue
        largo = struct.unpack(">H", datos[i + 2:i + 4])[0]
        if 0xC0 <= marca <= 0xCF and marca not in (0xC4, 0xC8, 0xCC):
            alto, ancho_px = struct.unpack(">HH", datos[i + 5:i + 9])
            if not ancho_px or not alto:
                raise ValueError("JPEG sin medidas")
            return ancho_px, alto, datos[i + 9]
        i += 2 + largo
    raise ValueError("JPEG sin medidas")


def png_a_rgb(datos: bytes, max_pixeles: int = 4_000_000) -> tuple[int, int, bytes]:
    """Un PNG de 8 bits sin entrelazar (el del lienzo de firma), sobre blanco, en RGB. ValueError si es de otra."""
    if datos[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no es un PNG")
    i, comprimido, cab = 8, bytearray(), None
    while i + 8 <= len(datos):
        largo = struct.unpack(">I", datos[i:i + 4])[0]
        tipo, cuerpo = datos[i + 4:i + 8], datos[i + 8:i + 8 + largo]
        if tipo == b"IHDR":
            cab = struct.unpack(">IIBBBBB", cuerpo)
        elif tipo == b"IDAT":
            comprimido += cuerpo
        i += 12 + largo
    if cab is None or cab[2] != 8 or cab[3] not in (0, 2, 4, 6) or cab[6] != 0:
        raise ValueError("PNG de una clase que no se usa aquí")
    w, h, canales = cab[0], cab[1], {0: 1, 2: 3, 4: 2, 6: 4}[cab[3]]
    if not w or not h or w * h > max_pixeles:
        raise ValueError("PNG demasiado grande")
    paso, esperado = w * canales, (w * canales + 1) * h
    try:
        crudo = zlib.decompressobj().decompress(bytes(comprimido), esperado)
    except zlib.error:
        raise ValueError("PNG dañado") from None
    if len(crudo) != esperado:
        raise ValueError("PNG dañado")
    previa, salida = bytearray(paso), bytearray()
    for y in range(h):
        filtro, fila = crudo[y * (paso + 1)], bytearray(crudo[y * (paso + 1) + 1:(y + 1) * (paso + 1)])
        for x in range(paso if filtro else 0):
            a = fila[x - canales] if x >= canales else 0
            b, c = previa[x], previa[x - canales] if x >= canales else 0
            if filtro == 1:
                suma = a
            elif filtro == 2:
                suma = b
            elif filtro == 3:
                suma = (a + b) // 2
            elif filtro == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                suma = a if pa <= pb and pa <= pc else b if pb <= pc else c
            else:
                raise ValueError("PNG dañado")
            fila[x] = (fila[x] + suma) & 255
        previa = fila
        for x in range(0, paso, canales):
            alfa = fila[x + canales - 1] if canales in (2, 4) else 255
            color = fila[x:x + 3] if canales >= 3 else bytes([fila[x]]) * 3
            salida += bytes((v * alfa + 255 * (255 - alfa)) // 255 for v in color)
    return w, h, bytes(salida)


def _n(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


class Pdf:
    def __init__(self, titulo: str):
        self.titulo = titulo
        self.paginas: list[list[bytes]] = []
        self.imagenes: list[tuple[bytes, bytes]] = []  # (diccionario, datos)

    def pagina(self) -> None:
        self.paginas.append([])

    def _pon(self, orden: bytes, pagina: int | None) -> None:
        self.paginas[-1 if pagina is None else pagina].append(orden)

    def texto(self, x: float, y: float, texto: str, tamano: float = 9.5, negrita: bool = False, gris: float = 0,
              derecha: bool = False, pagina: int | None = None) -> None:
        """Una línea con la base en `y`. Con `derecha`, acaba en `x`."""
        if derecha:
            x -= ancho(texto, tamano, negrita)
        cuerpo = winansi(texto).replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        self._pon(f"BT {_n(gris)} g /F{2 if negrita else 1} {_n(tamano)} Tf {_n(x)} {_n(ALTO - y)} Td (".encode()
                  + cuerpo + b") Tj ET", pagina)

    def linea(self, x1: float, y1: float, x2: float, y2: float, grosor: float = 0.5, gris: float = 0.8) -> None:
        self._pon(f"{_n(gris)} G {_n(grosor)} w {_n(x1)} {_n(ALTO - y1)} m {_n(x2)} {_n(ALTO - y2)} l S".encode(), None)

    def caja(self, x: float, y: float, w: float, h: float, gris: float = 0.96) -> None:
        self._pon(f"{_n(gris)} g {_n(x)} {_n(ALTO - y - h)} {_n(w)} {_n(h)} re f".encode(), None)

    def _imagen(self, w: int, h: int, color: str, filtro: str, datos: bytes) -> int:
        self.imagenes.append((f"/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /{color}"
                              f" /BitsPerComponent 8 /Filter /{filtro}".encode(), datos))
        return len(self.imagenes)

    def _coloca(self, n: int, w: int, h: int, x: float, y: float, max_w: float, max_h: float) -> tuple[float, float]:
        escala = min(max_w / w, max_h / h)
        aw, ah = w * escala, h * escala
        self._pon(f"q {_n(aw)} 0 0 {_n(ah)} {_n(x)} {_n(ALTO - y - ah)} cm /I{n} Do Q".encode(), None)
        return aw, ah

    def jpeg(self, datos: bytes, x: float, y: float, max_w: float, max_h: float) -> tuple[float, float]:
        w, h, canales = medidas_jpeg(datos)
        if canales not in (1, 3):
            raise ValueError("JPEG con unos colores que no se usan aquí")
        n = self._imagen(w, h, "DeviceGray" if canales == 1 else "DeviceRGB", "DCTDecode", datos)
        return self._coloca(n, w, h, x, y, max_w, max_h)

    def png(self, datos: bytes, x: float, y: float, max_w: float, max_h: float) -> tuple[float, float]:
        w, h, rgb = png_a_rgb(datos)
        return self._coloca(self._imagen(w, h, "DeviceRGB", "FlateDecode", zlib.compress(rgb)), w, h, x, y, max_w,
                            max_h)

    def bytes(self) -> bytes:
        objetos: list[bytes] = []

        def nuevo(cuerpo: bytes) -> int:
            objetos.append(cuerpo)
            return len(objetos)

        def flujo(cabecera: bytes, datos: bytes) -> bytes:
            return b"<< " + cabecera + f" /Length {len(datos)} >>\nstream\n".encode() + datos + b"\nendstream"

        catalogo, arbol = nuevo(b""), nuevo(b"")
        fuentes = [nuevo(b"<< /Type /Font /Subtype /Type1 /BaseFont /" + f + b" /Encoding /WinAnsiEncoding >>")
                   for f in (b"Helvetica", b"Helvetica-Bold")]
        fotos = [nuevo(flujo(cab, datos)) for cab, datos in self.imagenes]
        recursos = (f"<< /Font << /F1 {fuentes[0]} 0 R /F2 {fuentes[1]} 0 R >>"
                    + (" /XObject << " + " ".join(f"/I{i} {o} 0 R" for i, o in enumerate(fotos, 1)) + " >>"
                       if fotos else "") + " >>")
        hojas = []
        for ordenes in self.paginas:
            c = nuevo(flujo(b"/Filter /FlateDecode", zlib.compress(b"\n".join(ordenes))))
            hojas.append(nuevo(f"<< /Type /Page /Parent {arbol} 0 R /MediaBox [0 0 {ANCHO} {ALTO}] /Resources"
                               f" {recursos} /Contents {c} 0 R >>".encode()))
        titulo = "feff" + self.titulo.encode("utf-16-be").hex()
        info = nuevo(f"<< /Title <{titulo}> >>".encode())
        objetos[catalogo - 1] = (f"<< /Type /Catalog /Pages {arbol} 0 R /Lang (es-ES)"
                                 " /ViewerPreferences << /DisplayDocTitle true >> >>").encode()
        objetos[arbol - 1] = (f"<< /Type /Pages /Count {len(hojas)} /Kids ["
                              + " ".join(f"{h} 0 R" for h in hojas) + "] >>").encode()
        salida, sitios = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for i, o in enumerate(objetos, 1):
            sitios.append(len(salida))
            salida += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
        xref = len(salida)
        salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
        salida += b"".join(f"{p:010d} 00000 n \n".encode() for p in sitios)
        salida += (f"trailer\n<< /Size {len(objetos) + 1} /Root {catalogo} 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n"
                   "%%EOF\n").encode()
        return bytes(salida)
