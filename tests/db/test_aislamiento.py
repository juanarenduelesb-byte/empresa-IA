"""Separación entre clientes (plan S3: «el acceso cruzado falla siempre por diseño»)."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from varios.db.repositorio import NoEncontrado, Repositorio
from varios.db.sesion import sesion_de_cliente
from varios.procesos.motor import Identidad


def _quien(cliente, usuario):
    return Identidad(usuario=str(usuario), tenant=str(cliente), roles=frozenset({"aprobador"}))


def test_cada_cliente_solo_ve_lo_suyo(motor_app, dos_clientes):
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    with sesion_de_cliente(motor_app, ca) as s:
        sol = Repositorio(s, _quien(ca, ua)).crear_solicitud(ua, "Abrir siniestro de prueba")
    with sesion_de_cliente(motor_app, cb) as s:
        repo = Repositorio(s, _quien(cb, ub))
        assert repo.solicitudes() == []
        with pytest.raises(NoEncontrado):
            repo.solicitud(sol.id)
        # Ni siquiera saltándose el repositorio: RLS en PostgreSQL.
        assert s.execute(text("SELECT count(*) FROM solicitud")).scalar() == 0
        assert s.execute(text("SELECT count(*) FROM cliente")).scalar() == 1


def test_el_cliente_de_la_peticion_se_ignora(motor_app, dos_clientes):
    (ca, ua), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    with sesion_de_cliente(motor_app, ca) as s:
        sol = Repositorio(s, _quien(ca, ua)).crear_solicitud(ua, "Prueba", cliente_id=cb)
        assert sol.cliente_id == ca


def test_escribir_en_otro_cliente_falla(motor_app, dos_clientes):
    (ca, ua), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    with pytest.raises(DBAPIError):
        with sesion_de_cliente(motor_app, cb) as s:
            s.execute(text("INSERT INTO solicitud (id, cliente_id, autor_id, titulo, descripcion) "
                           "VALUES (:i, :c, :a, 'intruso', '')"), {"i": uuid.uuid4(), "c": ca, "a": ua})


def test_sin_cliente_no_se_ve_nada(motor_app, dos_clientes):
    with motor_app.connect() as c:
        assert c.execute(text("SELECT count(*) FROM solicitud")).scalar() == 0
        assert c.execute(text("SELECT count(*) FROM usuario")).scalar() == 0


def test_auditoria_inmutable(motor_app, motor_admin, dos_clientes):
    ca, ua = dos_clientes["A"]
    with sesion_de_cliente(motor_app, ca) as s:
        ev = Repositorio(s, _quien(ca, ua)).registrar("prueba", "objeto:1", None, "X", "prueba")
    for sql in ("UPDATE evento_auditoria SET motivo = 'cambiado' WHERE id = :i",
                "DELETE FROM evento_auditoria WHERE id = :i"):
        for motor in (motor_app, motor_admin):  # ni la aplicación ni el propietario
            with pytest.raises(DBAPIError):
                with motor.begin() as c:
                    c.execute(text("SELECT set_config('varios.cliente_id', :c, true)"), {"c": str(ca)})
                    c.execute(text(sql), {"i": ev.id})


def test_nadie_se_aprueba_a_si_mismo(motor_app, dos_clientes):
    ca, ua = dos_clientes["A"]
    with sesion_de_cliente(motor_app, ca) as s:
        sol = Repositorio(s, _quien(ca, ua)).crear_solicitud(ua, "Necesita aprobación", riesgo="medio")
    with pytest.raises(DBAPIError):
        with sesion_de_cliente(motor_app, ca) as s:
            s.execute(text("INSERT INTO aprobacion (id, cliente_id, solicitud_id, objeto, version, solicitada_por, "
                           "aprobador_id, decision, decidida_en) VALUES (:i, :c, :s, 'entregable', 1, :u, :u, "
                           "'aprobada', now())"), {"i": uuid.uuid4(), "c": ca, "s": sol.id, "u": str(ua)})


def test_ninguna_tabla_de_cliente_deja_ver_filas_de_otro(base, motor_admin, motor_app):
    """Repaso del 27/11 (tanda 23:30): `test_rls_forzada_en_todas_las_tablas` mira que la RLS esté activada, pero no
    que la política de cada tabla filtre de verdad. Aquí se recorren TODAS las tablas con `cliente_id` (también las que
    se añadan mañana) con la semilla cargada en los dos clientes: con el rol de la aplicación, nadie ve una fila de otro
    cliente, y sin cliente no se ve ninguna. Además, el rol de la aplicación no puede saltarse la RLS."""
    from varios.db.semilla import _id, cargar  # noqa: PLC0415

    cargar(base[0])
    with motor_admin.connect() as c:
        tablas = c.execute(text("SELECT table_name FROM information_schema.columns WHERE table_schema = 'public' "
                                "AND column_name = 'cliente_id' ORDER BY table_name")).scalars().all()
        rol = c.execute(text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = 'varios_app'")).one()
        suyas = c.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                               "AND tableowner = 'varios_app'")).scalars().all()
        clientes = [_id("cliente", "atalaya"), _id("cliente", "senuelo")]
        # Para que la prueba pruebe algo: como administrador hay filas de los dos clientes en estas tablas.
        for t in ("usuario", "solicitud", "poliza", "evento_auditoria"):
            con_filas = c.execute(text(f"SELECT count(DISTINCT cliente_id) FROM {t} WHERE cliente_id = ANY(:c)"),
                                  {"c": clientes}).scalar()
            assert con_filas == 2, t
    assert len(tablas) >= 10 and {"poliza", "solicitud", "tarea", "aprobacion", "evento_auditoria"} <= set(tablas)
    assert not rol.rolsuper and not rol.rolbypassrls, "El rol de la aplicación no puede saltarse la RLS"
    assert not suyas, f"El rol de la aplicación es dueño de tablas (podría desactivar la RLS): {suyas}"
    for cid in clientes:
        with sesion_de_cliente(motor_app, cid) as s:
            for t in tablas:
                ajenas = s.execute(text(f"SELECT count(*) FROM {t} WHERE cliente_id IS NOT NULL "
                                        "AND cliente_id <> :c"), {"c": cid}).scalar()
                assert ajenas == 0, f"{t}: el cliente {cid} ve {ajenas} filas de otro"
    with motor_app.connect() as c:  # sin cliente en la sesión
        for t in tablas:
            assert c.execute(text(f"SELECT count(*) FROM {t} WHERE cliente_id IS NOT NULL")).scalar() == 0, t


def test_la_aplicacion_no_cambia_clientes_ni_usuarios(motor_app, dos_clientes):
    """Repaso del 28/11 (tanda 02:30): los papeles que deciden quién aprueba están en `usuario.roles` (N3a), pero el rol
    de la aplicación podía cambiarlos (UPDATE en `usuario`) y dar de alta, renombrar o borrar su propio cliente: la API
    nunca lo hace, así que con un fallo en el código bastaba para que alguien se diera el papel de aprobador. Mínimo
    privilegio (`OWASP-BD`): la aplicación solo lee `cliente` y `usuario`; las altas y los papeles, el administrador."""
    ca, ua = dos_clientes["A"]
    intentos = (
        "UPDATE usuario SET roles = '[\"aprobador\", \"socio\"]' WHERE id = :u",
        "INSERT INTO usuario (id, cliente_id, email, nombre, roles) "
        "VALUES (gen_random_uuid(), :c, 'nuevo@a.invalid', 'Nuevo', '[\"aprobador\"]')",
        "DELETE FROM usuario WHERE id = :u",
        "UPDATE cliente SET nombre = 'cambiado' WHERE id = :c",
        "DELETE FROM cliente WHERE id = :c",
    )
    for sql in intentos:
        with pytest.raises(DBAPIError, match="permission denied"):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql), {"u": ua, "c": ca})
    with sesion_de_cliente(motor_app, ca) as s:  # leer sí
        assert s.execute(text("SELECT roles FROM usuario WHERE id = :u"), {"u": ua}).scalar() == ["aprobador"]
        assert s.execute(text("SELECT count(*) FROM cliente")).scalar() == 1


def test_la_aplicacion_no_trabaja_con_un_usuario_que_se_salta_la_rls(base):
    # Repaso del 29/11: con el usuario propietario (superusuario aquí) en VARIOS_DATABASE_URL la API veía todo.
    import pytest

    from varios.db.sesion import UsuarioSinRLS, motor

    admin = motor(base[0])
    with pytest.raises(UsuarioSinRLS, match="se salta la RLS"):
        with admin.connect():
            pass
    admin.dispose()
    app = motor(base[1])
    with app.connect() as c:
        assert c.execute(text("SELECT current_user")).scalar() == "varios_app"
    app.dispose()


def test_la_aplicacion_no_trabaja_con_el_dueno_de_una_tabla(base, motor_admin):
    """Repaso del 29/11 (04:00): la comprobación de las 02:51 miraba superusuario y BYPASSRLS, pero no la propiedad.
    Con la RLS forzada el dueño ve solo lo suyo, pero puede quitarla (`ALTER TABLE … NO FORCE ROW LEVEL SECURITY`;
    se comprueba aquí mismo; `PG-PRIV-DOC`: el derecho a modificar un objeto es del dueño), y
    `test_ninguna_tabla_de_cliente_deja_ver_filas_de_otro` ya exige que `varios_app` no sea dueño de
    nada. Un usuario propietario sin ser superusuario (como el que crea las tablas fuera de Docker) se aceptaba."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url

    from varios.db.sesion import UsuarioSinRLS, motor

    rol = "dueno_prueba"
    with motor_admin.begin() as c:
        c.execute(text(f"CREATE ROLE {rol} LOGIN PASSWORD 'solo-pruebas' NOSUPERUSER NOBYPASSRLS"))
        c.execute(text(f"GRANT CREATE, USAGE ON SCHEMA public TO {rol}"))
        c.execute(text("CREATE TABLE tabla_de_prueba_dueno (id int)"))
        c.execute(text(f"ALTER TABLE tabla_de_prueba_dueno OWNER TO {rol}"))
    try:
        url = make_url(base[0]).set(username=rol, password="solo-pruebas").render_as_string(hide_password=False)
        # Lo que se evita: sin ser superusuario, el dueño quita la RLS de su tabla.
        directo = create_engine(url)
        with directo.begin() as c:
            c.execute(text("ALTER TABLE tabla_de_prueba_dueno ENABLE ROW LEVEL SECURITY"))
            c.execute(text("ALTER TABLE tabla_de_prueba_dueno FORCE ROW LEVEL SECURITY"))
            c.execute(text("ALTER TABLE tabla_de_prueba_dueno NO FORCE ROW LEVEL SECURITY"))
            c.execute(text("ALTER TABLE tabla_de_prueba_dueno DISABLE ROW LEVEL SECURITY"))
        directo.dispose()
        dueno = motor(url)
        with pytest.raises(UsuarioSinRLS, match="dueño"):
            with dueno.connect():
                pass
        dueno.dispose()
    finally:
        with motor_admin.begin() as c:
            c.execute(text("DROP TABLE tabla_de_prueba_dueno"))
            c.execute(text(f"REVOKE ALL ON SCHEMA public FROM {rol}"))
            c.execute(text(f"DROP ROLE {rol}"))


def test_la_aplicacion_no_trabaja_con_un_miembro_del_dueno_o_de_un_superusuario(base, motor_admin):
    """Repaso del 29/11 (05:30): la comprobación de las 04:00 miraba si el usuario era dueño de una tabla, pero no si
    era miembro del papel dueño. Con `GRANT dueño TO usuario` no es dueño de nada, pero `SET ROLE dueño` le deja
    quitar la RLS; con un papel superusuario, pasa a ser superusuario. Se comprueba aquí lo que hace y que se niega."""
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url

    from varios.db.sesion import UsuarioSinRLS, motor

    dueno, jefe, miembro = "dueno_grupo_prueba", "jefe_grupo_prueba", "miembro_prueba"
    with motor_admin.begin() as c:
        c.execute(text(f"CREATE ROLE {dueno} NOLOGIN NOSUPERUSER NOBYPASSRLS"))
        c.execute(text(f"CREATE ROLE {jefe} NOLOGIN SUPERUSER"))
        c.execute(text(f"CREATE ROLE {miembro} LOGIN PASSWORD 'solo-pruebas' NOSUPERUSER NOBYPASSRLS"))
        c.execute(text("CREATE TABLE tabla_de_prueba_grupo (id int)"))
        c.execute(text(f"ALTER TABLE tabla_de_prueba_grupo OWNER TO {dueno}"))
        c.execute(text(f"GRANT {dueno} TO {miembro}"))
    url = make_url(base[0]).set(username=miembro, password="solo-pruebas").render_as_string(hide_password=False)
    try:
        # Lo que se evita: sin ser dueño de nada, el miembro toma el papel del dueño y quita la RLS.
        directo = create_engine(url)
        with directo.begin() as c:
            assert c.execute(text("SELECT count(*) FROM pg_tables WHERE tableowner = current_user")).scalar() == 0
            c.execute(text(f"SET ROLE {dueno}"))
            c.execute(text("ALTER TABLE tabla_de_prueba_grupo ENABLE ROW LEVEL SECURITY"))
            c.execute(text("ALTER TABLE tabla_de_prueba_grupo DISABLE ROW LEVEL SECURITY"))
        directo.dispose()
        app = motor(url)
        with pytest.raises(UsuarioSinRLS, match="dueño"):
            with app.connect():
                pass
        app.dispose()
        with motor_admin.begin() as c:
            c.execute(text(f"REVOKE {dueno} FROM {miembro}"))
            c.execute(text(f"GRANT {jefe} TO {miembro}"))
        app = motor(url)
        with pytest.raises(UsuarioSinRLS, match="se salta la RLS"):
            with app.connect():
                pass
        app.dispose()
    finally:
        with motor_admin.begin() as c:
            c.execute(text("DROP TABLE tabla_de_prueba_grupo"))
            for rol in (miembro, jefe, dueno):
                c.execute(text(f"DROP ROLE {rol}"))


def test_ninguna_referencia_apunta_a_otro_cliente(motor_app, dos_clientes):
    """Repaso del 29/11 (05:30, D-038): las claves foráneas se comprueban sin RLS (`PG-RLS-DOC`), así que la base
    aceptaba, con el cliente A fijado, un encargo de A con autor de B o una tarea de A colgada del encargo de B. Ahora
    lo rechaza la propia base (0006); lo de siempre sigue funcionando y el borrado en cascada no cambia."""
    (ca, ua), (cb, ub) = dos_clientes["A"], dos_clientes["B"]
    sol_a, sol_b = uuid.uuid4(), uuid.uuid4()
    for cid, uid, sid in ((ca, ua, sol_a), (cb, ub, sol_b)):
        with sesion_de_cliente(motor_app, cid) as s:
            s.execute(text("INSERT INTO solicitud (id, cliente_id, autor_id, titulo) VALUES (:s, :c, :u, 'Inventado')"),
                      {"s": sid, "c": cid, "u": uid})
    ajenos = (
        ("INSERT INTO solicitud (id, cliente_id, autor_id, titulo) VALUES (gen_random_uuid(), :c, :ub, 'x')"),
        ("INSERT INTO tarea (id, cliente_id, solicitud_id, titulo, responsable) "
         "VALUES (gen_random_uuid(), :c, :sb, 'x', 'agente:prueba')"),
        ("INSERT INTO aprobacion (id, cliente_id, solicitud_id, objeto, version, solicitada_por) "
         "VALUES (gen_random_uuid(), :c, :sb, 'entregable', 1, 'agente:prueba')"),
        ("INSERT INTO ejecucion_modelo (id, cliente_id, solicitud_id, proveedor, modelo, version_instrucciones, "
         "resultado) VALUES (gen_random_uuid(), :c, :sb, 'simulado', 'simulado', 'v1', 'ok')"),
    )
    for sql in ajenos:
        with pytest.raises(DBAPIError, match="mismo_cliente"):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql), {"c": ca, "ub": ub, "sb": sol_b})
    with sesion_de_cliente(motor_app, ca) as s:  # lo propio, sí; y el borrado en cascada sigue
        s.execute(text("INSERT INTO tarea (id, cliente_id, solicitud_id, titulo, responsable) "
                       "VALUES (gen_random_uuid(), :c, :s, 'x', 'agente:prueba')"), {"c": ca, "s": sol_a})
        s.execute(text("DELETE FROM solicitud WHERE id = :s"), {"s": sol_a})
        assert s.execute(text("SELECT count(*) FROM tarea WHERE solicitud_id = :s"), {"s": sol_a}).scalar() == 0


def test_ficha_fuente_no_une_fichas_ni_fuentes_de_otro_cliente(motor_app, motor_admin, dos_clientes):
    """Repaso del 29/11 (07:50, 0007): la 0006 dejó fuera `ficha_fuente` y, como las claves foráneas se saltan la RLS,
    con el cliente A fijado la base aceptaba unir la ficha de B o una fuente de B. Una ficha de A que cita una fuente
    común o suya sigue valiendo, y el administrador tampoco puede cruzar clientes."""
    (ca, _), (cb, _) = dos_clientes["A"], dos_clientes["B"]
    ids = {}
    for letra, cid in (("A", ca), ("B", cb)):
        ids[letra] = (uuid.uuid4(), uuid.uuid4())
        with sesion_de_cliente(motor_app, cid) as s:
            s.execute(text("INSERT INTO fuente (id, cliente_id, codigo, titulo) VALUES (:u, :c, 'F-INV', 'Inventada')"),
                      {"u": ids[letra][1], "c": cid})
            s.execute(text("INSERT INTO ficha_conocimiento (id, cliente_id, codigo, titulo, cuerpo) "
                           "VALUES (:f, :c, 'ficha-inventada', 'Inventada', 'Texto inventado')"),
                      {"f": ids[letra][0], "c": cid})
    comun = uuid.uuid4()
    with motor_admin.begin() as c:
        c.execute(text("INSERT INTO fuente (id, cliente_id, codigo, titulo) VALUES (:u, NULL, :co, 'Común inventada')"),
                  {"u": comun, "co": f"COMUN-{comun.hex[:8]}"})
    (fa, ua), (fb, ub) = ids["A"], ids["B"]
    sql = "INSERT INTO ficha_fuente (ficha_id, fuente_id, cliente_id) VALUES (:f, :u, :c)"
    for ficha, fuente in ((fb, ua), (fa, ub), (fb, ub)):
        with pytest.raises(DBAPIError, match="mismo_cliente"):
            with sesion_de_cliente(motor_app, ca) as s:
                s.execute(text(sql), {"f": ficha, "u": fuente, "c": ca})
    with pytest.raises(DBAPIError, match="mismo_cliente"):  # el administrador se salta la RLS, no la regla
        with motor_admin.begin() as c:
            c.execute(text(sql), {"f": fa, "u": ub, "c": ca})
    with pytest.raises(DBAPIError, match="mismo_cliente"):  # cambiar una fila buena a una fuente ajena tampoco
        with sesion_de_cliente(motor_app, ca) as s:
            s.execute(text(sql), {"f": fa, "u": ua, "c": ca})
            s.execute(text("UPDATE ficha_fuente SET fuente_id = :u WHERE ficha_id = :f"), {"u": ub, "f": fa})
    with sesion_de_cliente(motor_app, ca) as s:  # lo propio y lo común, sí
        s.execute(text(sql), {"f": fa, "u": ua, "c": ca})
        s.execute(text(sql), {"f": fa, "u": comun, "c": ca})
        assert s.execute(text("SELECT count(*) FROM ficha_fuente WHERE ficha_id = :f"), {"f": fa}).scalar() == 2
