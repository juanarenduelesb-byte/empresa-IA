"""Comprueba el contraste de la paleta de la web (WCAG 2.x, AA = 4,5).

Uso: python3 web/varios/comprobar_contraste.py
Sale con error si algún par de texto baja de 4,5. Los colores son los de MARCA.md §4;
si cambian allí, cambian aquí y en el CSS.
"""

import sys

PALETA = {
    "claro": {
        "fondo": "#EDF2F3",
        "superficie": "#FFFFFF",
        "elevada": "#E1E9EA",
        "texto": "#0C1416",
        "secundario": "#445258",
        "apagado": "#56646A",
        "acento": "#0A6B76",
        "sobre_acento": "#FFFFFF",
        "acento_suave": "#D9EAEC",
        "excepcion": "#7E520D",
    },
    "oscuro": {
        "fondo": "#06090A",
        "superficie": "#11181A",
        "elevada": "#192225",
        "texto": "#EDF3F4",
        "secundario": "#A9B6BA",
        "apagado": "#93A2A7",
        "acento": "#5ED3C8",
        "sobre_acento": "#03201D",
        "acento_suave": "#0F2E30",
        "excepcion": "#F2C35B",
    },
}


def luminancia(hexa: str) -> float:
    canales = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lineales = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
    return 0.2126 * lineales[0] + 0.7152 * lineales[1] + 0.0722 * lineales[2]


def contraste(a: str, b: str) -> float:
    claro, oscuro = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


def main() -> int:
    fallos = 0
    for modo, p in PALETA.items():
        print(f"Modo {modo}")
        pares = [(t, s) for t in ("texto", "secundario", "apagado", "acento", "excepcion") for s in ("fondo", "superficie", "elevada")]
        pares += [("sobre_acento", "acento"), ("acento", "acento_suave")]
        for t, s in pares:
            c = contraste(p[t], p[s])
            marca = "ok" if c >= 4.5 else "FALLA"
            fallos += c < 4.5
            print(f"  {t:13} sobre {s:12} {c:5.2f}  {marca}")
    print("Todo en AA." if not fallos else f"{fallos} pares por debajo de 4,5.")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
