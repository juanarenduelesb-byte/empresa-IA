"""HTTPS en la wifi del centro (D0, D-042): una autoridad propia del centro y el certificado del servidor.

Cómo lo resuelven otros y qué tomamos: **mkcert** (https://github.com/FiloSottile/mkcert) crea una autoridad
local, la instala en los dispositivos y con ella firma certificados para nombres e IP locales; los navegadores
confían en ellos sin avisos. Copiamos esa idea dentro del programa en vez de instalar mkcert: la primera vez que
se arranca con `--red`, se crea la autoridad del centro (10 años) y un certificado del servidor para
`localhost`, `127.0.0.1` y la IP de este ordenador en la wifi, firmado por ella. uvicorn lo sirve con
`ssl_keyfile` y `ssl_certfile` (https://www.uvicorn.org/settings/#https). Las tablets instalan la autoridad
desde el QR de Gestión › Tablets y móviles (`/autoridad.crt`).

- Claves EC P-256 (las que usa mkcert por defecto para el servidor, y las que admiten todos los navegadores).
- El certificado del servidor dura 825 días, el máximo que aceptan iOS y macOS para certificados de servidor
  (nota HT210176 de Apple, «Requirements for trusted certificates in iOS 13 and macOS 10.15»); se rehace solo
  si cambia la IP, le quedan menos de 30 días o no cuadra con su clave o con la autoridad.
- Todo en `centro-https/` junto a la base; las claves privadas solo legibles por el usuario del ordenador.
  La clave de la autoridad no sale nunca del ordenador: la tablet solo recibe su certificado (público).
"""

from __future__ import annotations

import ipaddress
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from . import disco

DIAS_AUTORIDAD = 3650
DIAS_SERVIDOR = 825
RENOVAR_DIAS = 30


def carpeta_de(base: Path) -> Path:
    """`centro.sqlite` → `centro-https/`."""
    base = Path(base)
    return base.with_name(f"{base.stem}-https")


def _escribe_clave(ruta: Path, clave: ec.EllipticCurvePrivateKey) -> None:
    datos = clave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
    disco.escribe(ruta, datos)


def _lee_clave(ruta: Path) -> ec.EllipticCurvePrivateKey:
    return serialization.load_pem_private_key(ruta.read_bytes(), password=None)


def _lee_certificado(ruta: Path) -> x509.Certificate | None:
    """El certificado, o None si no está o un corte de luz lo dejó vacío: entonces se rehace, y el programa arranca."""
    try:
        return x509.load_pem_x509_certificate(ruta.read_bytes())
    except (OSError, ValueError):
        return None


def _nombre(texto: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, texto),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Programa de centros")])


def _autoridad(carpeta: Path, centro: str, ahora: datetime) -> tuple[x509.Certificate, ec.EllipticCurvePrivateKey]:
    crt, key = carpeta / "autoridad.crt", carpeta / "autoridad.key"
    actual = _lee_certificado(crt)
    if actual is not None and key.is_file():
        try:
            clave = _lee_clave(key)
        except (ValueError, TypeError):
            clave = None
        if clave is not None and clave.public_key() == actual.public_key():
            return actual, clave
    clave = ec.generate_private_key(ec.SECP256R1())
    nombre = _nombre(f"Autoridad de {centro}"[:64])
    publica = clave.public_key()
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(publica)
            .serial_number(x509.random_serial_number())
            .not_valid_before(ahora - timedelta(minutes=5)).not_valid_after(ahora + timedelta(days=DIAS_AUTORIDAD))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True,
                                         content_commitment=False, key_encipherment=False, data_encipherment=False,
                                         key_agreement=False, encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(publica), critical=False)
            .sign(clave, hashes.SHA256()))
    _escribe_clave(key, clave)
    disco.escribe(crt, cert.public_bytes(serialization.Encoding.PEM))
    return cert, clave


def _nombres_del(cert: x509.Certificate) -> tuple[set[str], set[str]]:
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return set(), set()
    return set(san.get_values_for_type(x509.DNSName)), {str(i) for i in san.get_values_for_type(x509.IPAddress)}


def _cuadran(cert: x509.Certificate, clave: Path, autoridad: x509.Certificate) -> bool:
    """El certificado lo firmó esta autoridad y la clave es la suya. Si se borró la autoridad o un corte dejó escrita
    solo la clave nueva, se rehace: si no, las tablets no se fían o el programa no arranca con `--red` (24/12)."""
    try:
        cert.verify_directly_issued_by(autoridad)
        return _lee_clave(clave).public_key() == cert.public_key()
    except (ValueError, TypeError, InvalidSignature):
        return False


def preparar(base: Path, centro: str, ip: str | None, ahora: datetime | None = None) -> dict:
    """Deja lista la autoridad y un certificado del servidor válido para `ip`. Devuelve las rutas."""
    ahora = ahora or datetime.now(UTC)
    carpeta = carpeta_de(base)
    carpeta.mkdir(parents=True, exist_ok=True)
    autoridad, clave_autoridad = _autoridad(carpeta, centro, ahora)
    crt, key = carpeta / "servidor.crt", carpeta / "servidor.key"
    ips = {"127.0.0.1"} | ({ip} if ip else set())
    actual = _lee_certificado(crt)
    if actual is not None and key.is_file():
        _, sus_ips = _nombres_del(actual)
        vale = (ips <= sus_ips and _cuadran(actual, key, autoridad)
                and actual.not_valid_after_utc - ahora > timedelta(days=RENOVAR_DIAS))
        if vale:
            return {"carpeta": carpeta, "certificado": crt, "clave": key, "autoridad": carpeta / "autoridad.crt"}
    clave = ec.generate_private_key(ec.SECP256R1())
    publica = clave.public_key()
    nombres = [x509.DNSName("localhost")] + [x509.IPAddress(ipaddress.ip_address(i)) for i in sorted(ips)]
    cert = (x509.CertificateBuilder().subject_name(_nombre(ip or "localhost")).issuer_name(autoridad.subject)
            .public_key(publica).serial_number(x509.random_serial_number())
            .not_valid_before(ahora - timedelta(minutes=5)).not_valid_after(ahora + timedelta(days=DIAS_SERVIDOR))
            .add_extension(x509.SubjectAlternativeName(nombres), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=False, key_cert_sign=False,
                                         crl_sign=False, content_commitment=False, data_encipherment=False,
                                         key_agreement=False, encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(clave_autoridad.public_key()),
                           critical=False)
            .sign(clave_autoridad, hashes.SHA256()))
    _escribe_clave(key, clave)
    disco.escribe(crt, cert.public_bytes(serialization.Encoding.PEM))
    return {"carpeta": carpeta, "certificado": crt, "clave": key, "autoridad": carpeta / "autoridad.crt"}


def huella(ruta_crt: Path) -> str:
    """SHA-256 del certificado, en grupos (para comprobar en la tablet que es la autoridad del centro)."""
    cert = x509.load_pem_x509_certificate(Path(ruta_crt).read_bytes())
    h = cert.fingerprint(hashes.SHA256()).hex().upper()
    return ":".join(h[i:i + 2] for i in range(0, len(h), 2))
