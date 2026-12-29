#!/usr/bin/env python3
"""Copia de la base del sistema de referencia y su restauración comprobada (Q16, plan S11).

Con el Docker del repositorio en marcha:
    python3 tools/copia_bd.py hacer ~/copias-esclusa
    python3 tools/copia_bd.py restaurar ~/copias-esclusa/varios-….dump
Con un PostgreSQL sin Docker, además `--url postgresql://postgres@localhost:5432/varios` (la contraseña, en PGPASSWORD).

- Solo usa lo que trae PostgreSQL (`pg_dump`, `pg_restore`, `psql`) y la biblioteca estándar.
- Junto a la copia va un `.json` con la huella del archivo y, por tabla, cuántas filas hay y la huella de lo que dicen,
  sacadas del mismo instante que la copia.
- **Restaurar nunca pisa nada:** crea una base nueva al lado, la compara tabla a tabla y mira que siga la separación
  entre clientes. Si algo no casa, lo dice y sale con error.
- **Lo restaurado queda parado** para todos los clientes: lo que se abrió o se envió después de la copia no consta en
  ella y se repetiría. Quita la parada una persona cuando lo ha mirado (processes/runbooks/restauracion.md).
- **La copia no va cifrada** y lleva todo, también los textos que se hayan borrado después. Con datos
  reales no vale así.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

RAIZ = Path(__file__).resolve().parent.parent
APP = "varios_app"
FIN = "--fin--"
# Todo lo que protege los datos: RLS, políticas, permisos (también por columna), disparadores y restricciones.
# De los CHECK, el nombre: PostgreSQL reescribe su texto al restaurar aunque digan lo mismo.
SEGURIDAD = """
SELECT coalesce(json_agg(x ORDER BY x), '[]') FROM (
  SELECT concat_ws('|', 'tabla', relname, relrowsecurity, relforcerowsecurity,
         (SELECT string_agg(a::text, ',' ORDER BY a::text) FROM unnest(relacl) a)) x
    FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'S', 'v')
  UNION ALL SELECT concat_ws('|', 'politica', tablename, policyname, roles::text, cmd, qual, with_check)
    FROM pg_policies WHERE schemaname = 'public'
  UNION ALL SELECT concat_ws('|', 'columna', attrelid::regclass, attname, attacl::text) FROM pg_attribute
    WHERE attacl IS NOT NULL AND attrelid IN (SELECT oid FROM pg_class WHERE relnamespace = 'public'::regnamespace)
  UNION ALL SELECT concat_ws('|', 'disparador', tgrelid::regclass, pg_get_triggerdef(oid), tgenabled) FROM pg_trigger
    WHERE NOT tgisinternal
  UNION ALL SELECT concat_ws('|', 'restriccion', conrelid::regclass, conname, convalidated,
         CASE WHEN contype <> 'c' THEN pg_get_constraintdef(oid) END)
    FROM pg_constraint WHERE connamespace = 'public'::regnamespace
) s"""
PARAR = """
BEGIN;
WITH nuevas AS (
  INSERT INTO parada (id, cliente_id, motivo, puesta_por)
  SELECT gen_random_uuid(), c.id, :'motivo', 'sistema:restauracion' FROM cliente c
   WHERE NOT EXISTS (SELECT 1 FROM parada p WHERE p.cliente_id = c.id AND p.capacidad IS NULL AND p.quitada_en IS NULL)
  RETURNING id, cliente_id)
INSERT INTO evento_auditoria (cliente_id, actor, accion, objeto, despues, motivo, datos)
SELECT cliente_id, 'sistema:restauracion', 'parada_puesta', 'parada:' || id, 'puesta', :'motivo', '{"capacidad": "*"}'
  FROM nuevas;
COMMIT;"""


# Dónde dejan las versiones sueltas Debian, Ubuntu y Homebrew (Apple e Intel).
CLIENTES = ("/usr/lib/postgresql/{}/bin", "/opt/homebrew/opt/postgresql@{}/bin", "/usr/local/opt/postgresql@{}/bin")


class Fallo(RuntimeError):
    """Algo no está como tiene que estar. El mensaje es para quien lo lanza."""


class Servidor:
    """Dónde está PostgreSQL: en el contenedor `db` o en una dirección. La contraseña nunca va en la orden."""

    def __init__(self, url: str | None = None) -> None:
        self.entorno, self.base = dict(os.environ), "varios"
        if url is None:
            self.prefijo, self.conexion = ["docker", "compose", "exec", "-T", "db"], ["-U", "postgres"]
            return
        u = urlsplit(url)
        if not u.hostname or not u.path.strip("/"):
            raise Fallo("La dirección tiene que llevar servidor y base: postgresql://postgres@localhost:5432/varios")
        self.prefijo, self.base = [], u.path.strip("/")
        self.conexion = ["-h", u.hostname, "-p", str(u.port or 5432), "-U", unquote(u.username or "postgres")]
        if u.password:
            self.entorno["PGPASSWORD"] = unquote(u.password)

    def orden(self, programa: str, base: str, *args: str) -> list[str]:
        return [*self.prefijo, programa, *self.conexion, "-d", base, *args]

    def casar(self) -> None:
        """Una copia hecha con un `pg_dump` más nuevo que la base no se puede restaurar en ella: se busca el de su
        versión y, si no está, se dice antes de empezar. Lo vio GitHub el 29/12/2026 (cliente 18, base 16)."""
        if self.prefijo:
            return  # dentro del contenedor, el cliente es el de la base
        base = int(self.sql("SHOW server_version_num")) // 10000

        def mayor(entorno: dict) -> int:
            v = [re.search(r"(\d+)", self._version(p, entorno)) for p in ("pg_dump", "pg_restore")]
            return max(int(x.group(1)) for x in v)
        if mayor(self.entorno) <= base:
            return
        for sitio in CLIENTES:
            otro = {**self.entorno, "PATH": sitio.format(base) + os.pathsep + self.entorno.get("PATH", "")}
            if mayor(otro) == base:
                self.entorno = otro
                return
        raise Fallo(f"La base es PostgreSQL {base} y el pg_dump de este ordenador es más nuevo: su copia no se podría "
                    f"restaurar. Instala el cliente de PostgreSQL {base} o usa el contenedor (sin --url)")

    def _version(self, programa: str, entorno: dict) -> str:
        try:
            r = subprocess.run([programa, "--version"], env=entorno, stdout=subprocess.PIPE, check=True)
            return r.stdout.decode()
        except FileNotFoundError:
            raise Fallo(f"Falta «{programa}» en este ordenador") from None

    def lanzar(self, orden: list[str], **k) -> subprocess.CompletedProcess:
        try:
            r = subprocess.run(orden, env=self.entorno, cwd=RAIZ, stderr=subprocess.PIPE, **k)
        except FileNotFoundError:
            raise Fallo(f"Falta «{orden[0]}» en este ordenador") from None
        if r.returncode:
            raise Fallo(f"{' '.join(orden[:7])}…: {r.stderr.decode('utf-8', 'replace').strip()[-600:]}")
        return r

    def sql(self, texto: str, base: str | None = None, **variables: str) -> str:
        v = [x for k, valor in variables.items() for x in ("-v", f"{k}={valor}")]
        orden = self.orden("psql", base or self.base, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", *v)
        return self.lanzar(orden, input=texto.encode("utf-8"), stdout=subprocess.PIPE).stdout.decode("utf-8").strip()


def _de_tablas(tablas: list[str]) -> str:
    """Una fila por tabla: nombre, cuántas filas y la huella de su contenido, sin importar el orden."""
    partes = [f"SELECT '{t}' t, count(*) n, md5(coalesce(string_agg(h, '' ORDER BY h), '')) h "
              f"FROM (SELECT md5(x::text) h FROM public.\"{t}\" x) s" for t in tablas]
    return "SELECT json_object_agg(t, json_build_array(n, h) ORDER BY t) FROM (" + " UNION ALL ".join(partes) + ") x"


FIJO = "SET timezone = 'UTC'; SET datestyle = 'ISO, YMD'; SET intervalstyle = 'postgres'; SET extra_float_digits = 1;"
TABLAS = "SELECT coalesce(json_agg(tablename ORDER BY tablename), '[]') FROM pg_tables WHERE schemaname = 'public'"


def retrato(srv: Servidor, base: str) -> dict:
    """Lo que hay en una base que no está cambiando."""
    tablas = json.loads(srv.sql(TABLAS, base))
    if "alembic_version" not in tablas:
        raise Fallo(f"La base «{base}» no es la del sistema: no tiene sus tablas")
    return {"tablas": json.loads(srv.sql(FIJO + _de_tablas(tablas), base)),
            "seguridad": json.loads(srv.sql(SEGURIDAD, base)),
            "version": srv.sql("SELECT version_num FROM alembic_version", base)}


class Foto:
    """Una sesión abierta que mira un instante fijo de la base; `pg_dump --snapshot` copia ese mismo instante. Sin
    esto, lo que entrara entre contar y copiar haría que una copia buena pareciera mala."""

    def __init__(self, srv: Servidor) -> None:
        self.p = subprocess.Popen(srv.orden("psql", srv.base, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1"),
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env=srv.entorno, cwd=RAIZ, text=True, encoding="utf-8")
        self.id = self.pide("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; " + FIJO + "SELECT pg_export_snapshot()")

    def pide(self, sql: str) -> str:
        try:
            self.p.stdin.write(f"{sql};\n\\echo {FIN}\n")
            self.p.stdin.flush()
        except BrokenPipeError:
            pass  # psql ya se ha ido: su mensaje sale abajo
        lineas = []
        for linea in self.p.stdout:
            if linea.strip() == FIN:
                return "\n".join(lineas).strip()
            lineas.append(linea.rstrip("\n"))
        raise Fallo("No se puede leer la base: " + self.p.stderr.read().strip()[-600:])

    def cerrar(self) -> None:
        self.p.stdin.close()
        self.p.wait(30)
        self.p.stdout.close()
        self.p.stderr.close()


def _huella(archivo: Path) -> str:
    with archivo.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def hacer(srv: Servidor, carpeta: Path) -> Path:
    carpeta = carpeta.expanduser().resolve()
    if carpeta.is_relative_to(RAIZ):
        raise Fallo("La copia lleva los datos de los clientes: no puede ir dentro del repositorio")
    carpeta.mkdir(parents=True, exist_ok=True, mode=0o700)
    destino = carpeta / f"{srv.base}-{datetime.now():%Y%m%d-%H%M%S}.dump"
    parcial = destino.with_suffix(".a-medias")
    srv.casar()
    foto = Foto(srv)
    try:
        tablas = json.loads(foto.pide(TABLAS))
        if "alembic_version" not in tablas:
            raise Fallo(f"La base «{srv.base}» no es la del sistema: no tiene sus tablas")
        ficha = {"base": srv.base, "hecha": datetime.now().astimezone().isoformat(timespec="seconds"),
                 "version": foto.pide("SELECT version_num FROM alembic_version"),
                 "postgres": foto.pide("SHOW server_version"),
                 "tablas": json.loads(foto.pide(_de_tablas(tablas))), "seguridad": json.loads(foto.pide(SEGURIDAD))}
        with open(os.open(parcial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            srv.lanzar(srv.orden("pg_dump", srv.base, "-Fc", f"--snapshot={foto.id}"), stdout=f)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        parcial.unlink(missing_ok=True)  # una copia a medias no puede parecer una copia
        raise
    finally:
        foto.cerrar()
    ficha |= {"sha256": _huella(parcial), "bytes": parcial.stat().st_size}
    nombre_ficha = destino.with_suffix(".json")
    with open(os.open(nombre_ficha, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        json.dump(ficha, f, ensure_ascii=False, indent=1)
    parcial.rename(destino)
    return destino


def leer_ficha(copia: Path) -> dict:
    ficha = copia.with_suffix(".json")
    if not copia.is_file() or not ficha.is_file():
        raise Fallo(f"Hacen falta los dos archivos juntos: {copia.name} y {ficha.name}")
    datos = json.loads(ficha.read_text(encoding="utf-8"))
    if _huella(copia) != datos["sha256"]:
        raise Fallo("La copia está dañada o cambiada: su huella no es la de su ficha. No se restaura")
    return datos


def diferencias(antes: dict, ahora: dict) -> list[str]:
    out = []
    if antes["version"] != ahora["version"]:
        out.append(f"Versión de la base: {antes['version']} → {ahora['version']}")
    for t in sorted({*antes["tablas"], *ahora["tablas"]}):
        a, b = antes["tablas"].get(t), ahora["tablas"].get(t)
        if a != b:
            out.append(f"Tabla {t}: " + (f"{a[0]} → {b[0]} filas" if a and b and a[0] != b[0] else
                                         "mismas filas, otro contenido" if a and b else "falta" if a else "sobra"))
    faltan, sobran = {*antes["seguridad"]} - {*ahora["seguridad"]}, {*ahora["seguridad"]} - {*antes["seguridad"]}
    out += [f"Protección que falta: {x[:160]}" for x in sorted(faltan)]
    return out + [f"Protección de más: {x[:160]}" for x in sorted(sobran)]


def restaurar(srv: Servidor, copia: Path, nueva: str | None = None) -> tuple[str, dict]:
    copia = copia.expanduser()
    ficha = leer_ficha(copia)
    nueva = nueva or f"restaurada_{datetime.now():%Y%m%d_%H%M%S}"
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,50}", nueva):
        raise Fallo("El nombre de la base nueva: minúsculas, números y guion bajo")
    if srv.sql("SELECT 1 FROM pg_database WHERE datname = :'n'", "postgres", n=nueva):
        raise Fallo(f"Ya existe la base «{nueva}»: restaurar no pisa nada. Elige otro nombre")
    papel = srv.sql("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = :'n'", "postgres", n=APP)
    if papel != "f":
        raise Fallo(f"En este servidor {'falta' if not papel else 'tiene demasiado poder'} el usuario {APP}, con "
                    "el que entra la aplicación. Con Docker lo crea la base al arrancar por primera vez")
    srv.casar()
    empieza = time.monotonic()
    srv.sql(f'CREATE DATABASE "{nueva}" TEMPLATE template0', "postgres")
    with copia.open("rb") as f:
        try:
            srv.lanzar(srv.orden("pg_restore", nueva, "--exit-on-error", "--single-transaction"), stdin=f,
                       stdout=subprocess.PIPE)
        except Fallo:
            srv.sql(f'DROP DATABASE "{nueva}"', "postgres")  # está vacía: si se queda, el siguiente intento choca
            raise
    mal = diferencias(ficha, retrato(srv, nueva))
    if mal:
        with contextlib.suppress(Fallo):  # se deja para mirarla, pero parada también, por si alguien la usa
            srv.sql(PARAR, nueva, motivo="Restaurada y NO igual que la copia: no se usa")
        raise Fallo(f"La base «{nueva}» no ha quedado igual que la copia. No la uses:\n- " + "\n- ".join(mal))
    motivo = f"Restaurado de la copia del {ficha['hecha'][:16].replace('T', ' ')}: mirar antes lo hecho después"
    srv.sql(PARAR, nueva, motivo=motivo)
    return nueva, ficha | {"segundos": round(time.monotonic() - empieza, 1)}


def main(args: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python3 tools/copia_bd.py", allow_abbrev=False,
                                description="Copia de la base y restauración comprobada. Sin --url, usa Docker.")
    p.add_argument("--url", help="postgresql://postgres@servidor:5432/varios (la contraseña, en PGPASSWORD)")
    s = p.add_subparsers(dest="que", required=True)
    s.add_parser("hacer").add_argument("carpeta", type=Path)
    r = s.add_parser("restaurar")
    r.add_argument("copia", type=Path)
    r.add_argument("--base", help="nombre de la base nueva")
    a = p.parse_args(args)
    try:
        srv = Servidor(a.url)
        if a.que == "hacer":
            copia = hacer(srv, a.carpeta)
            filas = sum(n for n, _ in leer_ficha(copia)["tablas"].values())
            print(f"Copia hecha: {copia} ({copia.stat().st_size / 1024:.0f} KB, {filas} filas) y su ficha .json.\n"
                  "No va cifrada: trátala como los datos. Hasta que no la restaures, no sabes si vale.")
        else:
            nueva, f = restaurar(srv, a.copia, a.base)
            print(f"Restaurada en la base «{nueva}», igual que la copia: {len(f['tablas'])} tablas y "
                  f"{sum(n for n, _ in f['tablas'].values())} filas, con sus permisos. Ha tardado {f['segundos']} s.\n"
                  "Todos los clientes están PARADOS. La base que había sigue como estaba.\n"
                  "Para usarla y qué mirar antes de quitar la parada: processes/runbooks/restauracion.md")
    except Fallo as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
