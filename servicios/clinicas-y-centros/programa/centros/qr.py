"""Códigos QR sin librerías (C2, N21): para que la tablet entre en el programa apuntando con la cámara.

Implementa la norma ISO/IEC 18004 en lo que hace falta aquí: modo byte (UTF-8), corrección de errores M
(recupera hasta un 15 % del código dañado), versiones 1 a 10 (hasta 213 bytes), las ocho máscaras y la elección
de la de menor penalización. Sigue paso a paso el algoritmo de referencia publicado por Project Nayuki
(«QR Code generator library», https://www.nayuki.io/page/qr-code-generator-library, licencia MIT), reescrito
y reducido a este caso. Sirve también para el QR tributario de VERI*FACTU (nivel M, Orden HAC/1177/2024 art. 21; la
URL la arma `verifactu.url_qr`).
"""

from __future__ import annotations

# Por versión (índice 1 a 10), nivel M: códigos de corrección por bloque y número de bloques (tabla 9 de la norma).
_ECC_POR_BLOQUE = [None, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26]
_BLOQUES = [None, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5]
_FORMATO_M = 0  # bits de formato del nivel M (L=1, M=0, Q=3, H=2)
VERSION_MAX = 10


def _modulos_datos(ver: int) -> int:
    """Módulos que quedan para datos y corrección tras los patrones fijos."""
    n = (16 * ver + 128) * ver + 64
    if ver >= 2:
        alin = ver // 7 + 2
        n -= (25 * alin - 10) * alin - 55
        if ver >= 7:
            n -= 36
    return n


def _capacidad(ver: int) -> int:
    """Bytes de datos (sin corrección) de la versión en nivel M."""
    return _modulos_datos(ver) // 8 - _ECC_POR_BLOQUE[ver] * _BLOQUES[ver]


def _mult(x: int, y: int) -> int:
    """Producto en GF(2^8) con el polinomio 0x11D."""
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def _divisor(grado: int) -> list[int]:
    res = [0] * (grado - 1) + [1]
    raiz = 1
    for _ in range(grado):
        for j in range(grado):
            res[j] = _mult(res[j], raiz)
            if j + 1 < grado:
                res[j] ^= res[j + 1]
        raiz = _mult(raiz, 0x02)
    return res


def _resto(datos: list[int], divisor: list[int]) -> list[int]:
    res = [0] * len(divisor)
    for b in datos:
        factor = b ^ res.pop(0)
        res.append(0)
        for i, coef in enumerate(divisor):
            res[i] ^= _mult(coef, factor)
    return res


def _codificar(datos: bytes) -> tuple[int, list[int]]:
    """Elige la versión mínima y devuelve los bytes finales (datos y corrección, entrelazados)."""
    for ver in range(1, VERSION_MAX + 1):
        bits_cuenta = 8 if ver <= 9 else 16
        if 4 + bits_cuenta + 8 * len(datos) <= _capacidad(ver) * 8:
            break
    else:
        raise ValueError(f"Texto demasiado largo para el QR ({len(datos)} bytes; caben {_capacidad(VERSION_MAX)}).")
    bits: list[int] = []

    def poner(valor: int, n: int) -> None:
        bits.extend((valor >> i) & 1 for i in reversed(range(n)))

    poner(0b0100, 4)  # modo byte
    poner(len(datos), bits_cuenta)
    for b in datos:
        poner(b, 8)
    cap = _capacidad(ver) * 8
    poner(0, min(4, cap - len(bits)))
    poner(0, (8 - len(bits) % 8) % 8)
    relleno = 0xEC
    while len(bits) < cap:
        poner(relleno, 8)
        relleno ^= 0xEC ^ 0x11
    palabras = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]

    nbloques, necc = _BLOQUES[ver], _ECC_POR_BLOQUE[ver]
    total = _modulos_datos(ver) // 8
    cortos = nbloques - total % nbloques
    largo_corto = total // nbloques
    div = _divisor(necc)
    bloques, k = [], 0
    for i in range(nbloques):
        trozo = palabras[k:k + largo_corto - necc + (0 if i < cortos else 1)]
        k += len(trozo)
        ecc = _resto(trozo, div)
        if i < cortos:
            trozo = trozo + [0]
        bloques.append(trozo + ecc)
    salida = []
    for i in range(len(bloques[0])):
        for j, blq in enumerate(bloques):
            if i != largo_corto - necc or j >= cortos:
                salida.append(blq[i])
    return ver, salida


class _Matriz:
    def __init__(self, ver: int):
        self.ver = ver
        self.n = ver * 4 + 17
        self.m = [[False] * self.n for _ in range(self.n)]
        self.fija = [[False] * self.n for _ in range(self.n)]

    def fijo(self, x: int, y: int, oscuro: bool) -> None:
        self.m[y][x] = oscuro
        self.fija[y][x] = True

    def alineaciones(self) -> list[int]:
        if self.ver == 1:
            return []
        num = self.ver // 7 + 2
        paso = (self.ver * 8 + num * 3 + 5) // (num * 4 - 4) * 2
        return list(reversed([self.n - 7 - i * paso for i in range(num - 1)] + [6]))

    def patrones(self) -> None:
        n = self.n
        for i in range(n):
            self.fijo(6, i, i % 2 == 0)
            self.fijo(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n:
                        self.fijo(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        pos = self.alineaciones()
        ult = len(pos) - 1
        for i, px in enumerate(pos):
            for j, py in enumerate(pos):
                if (i, j) in ((0, 0), (0, ult), (ult, 0)):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.fijo(px + dx, py + dy, max(abs(dx), abs(dy)) != 1)
        self.formato(0)
        if self.ver >= 7:
            resto = self.ver
            for _ in range(12):
                resto = (resto << 1) ^ ((resto >> 11) * 0x1F25)
            b = self.ver << 12 | resto
            for i in range(18):
                bit = bool((b >> i) & 1)
                a, c = n - 11 + i % 3, i // 3
                self.fijo(a, c, bit)
                self.fijo(c, a, bit)

    def formato(self, mascara: int) -> None:
        dato = _FORMATO_M << 3 | mascara
        resto = dato
        for _ in range(10):
            resto = (resto << 1) ^ ((resto >> 9) * 0x537)
        b = (dato << 10 | resto) ^ 0x5412

        def bit(i: int) -> bool:
            return bool((b >> i) & 1)

        n = self.n
        for i in range(6):
            self.fijo(8, i, bit(i))
        self.fijo(8, 7, bit(6))
        self.fijo(8, 8, bit(7))
        self.fijo(7, 8, bit(8))
        for i in range(9, 15):
            self.fijo(14 - i, 8, bit(i))
        for i in range(8):
            self.fijo(n - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.fijo(8, n - 15 + i, bit(i))
        self.fijo(8, n - 8, True)

    def datos(self, palabras: list[int]) -> None:
        n, i = self.n, 0
        derecha = n - 1
        while derecha >= 1:
            if derecha == 6:
                derecha = 5
            for vert in range(n):
                for j in range(2):
                    x = derecha - j
                    sube = ((derecha + 1) & 2) == 0
                    y = n - 1 - vert if sube else vert
                    if not self.fija[y][x] and i < len(palabras) * 8:
                        self.m[y][x] = bool((palabras[i >> 3] >> (7 - (i & 7))) & 1)
                        i += 1
            derecha -= 2

    def mascara(self, k: int) -> None:
        reglas = (
            lambda x, y: (x + y) % 2 == 0,
            lambda x, y: y % 2 == 0,
            lambda x, y: x % 3 == 0,
            lambda x, y: (x + y) % 3 == 0,
            lambda x, y: (x // 3 + y // 2) % 2 == 0,
            lambda x, y: x * y % 2 + x * y % 3 == 0,
            lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
            lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
        )
        regla = reglas[k]
        for y in range(self.n):
            for x in range(self.n):
                if not self.fija[y][x] and regla(x, y):
                    self.m[y][x] = not self.m[y][x]

    def penalizacion(self) -> int:
        n, m, p = self.n, self.m, 0
        lineas = [m[y] for y in range(n)] + [[m[y][x] for y in range(n)] for x in range(n)]
        patron = [True, False, True, True, True, False, True]
        for fila in lineas:
            racha, previo = 0, None
            for v in fila:
                if v == previo:
                    racha += 1
                else:
                    if racha >= 5:
                        p += 3 + racha - 5
                    racha, previo = 1, v
            if racha >= 5:
                p += 3 + racha - 5
            for i in range(n - 6):  # parecido al patrón de esquina, con cuatro claros delante o detrás
                if fila[i:i + 7] == patron:
                    antes = fila[max(0, i - 4):i]
                    despues = fila[i + 7:i + 11]
                    if not any(antes) or not any(despues):  # fuera del código cuenta como claro
                        p += 40
        for y in range(n - 1):
            for x in range(n - 1):
                if m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                    p += 3
        oscuros = sum(sum(f) for f in m)
        total = n * n
        k = (abs(oscuros * 20 - total * 10) + total - 1) // total - 1
        return p + max(0, k) * 10


def matriz(texto: str) -> list[list[bool]]:
    """Matriz del QR (True = módulo oscuro), sin el margen blanco."""
    ver, palabras = _codificar(texto.encode("utf-8"))
    mejor, puntos = None, None
    for k in range(8):
        q = _Matriz(ver)
        q.patrones()
        q.datos(palabras)
        q.mascara(k)
        q.formato(k)
        pen = q.penalizacion()
        if puntos is None or pen < puntos:
            mejor, puntos = q, pen
    return mejor.m


def svg(texto: str, margen: int = 4) -> str:
    """SVG del QR con su margen blanco (la norma pide 4 módulos), en un solo trazado."""
    m = matriz(texto)
    n = len(m) + 2 * margen
    trazos = "".join(f"M{x + margen},{y + margen}h1v1h-1z" for y, fila in enumerate(m) for x, v in enumerate(fila) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{n}" fill="#fff"/><path d="{trazos}" fill="#000"/></svg>')
