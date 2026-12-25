#!/usr/bin/env python3
"""Genera una página por cada programa construido (ES6): programa-<slug>.html, y la lista de programas.html.

    python3 web/varios/generar_programas.py

La cabecera y el pie salen de programas.html, para que haya un solo menú. Regla: en «hace» solo entra lo que en
servicios/*/TERMINADO.md está con ✔ (en Concesionario, lo construido con pantalla y prueba, y se dice que no está activado);
lo que falta va en «falta». Ni precios, ni clientes, ni «a la venta». Las capturas son de cada demo, con datos inventados.
"""
import html
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VERIFACTU = "El envío de facturas a Hacienda con VERI*FACTU"
LEGAL = "La revisión de los textos legales por un abogado"
PRUEBA = "Probarlo con un negocio de verdad"
ACTIVO = "Construido y en pruebas"
CENTRO = [
    "Agenda por persona y por sala, sin dobles citas",
    "Recordatorio por correo la víspera, si el centro lo enciende, y mensaje de WhatsApp escrito, a falta de pulsar enviar",
    "Caja con tickets, facturas, bonos y cierre del día",
    "Cada persona entra con su PIN; los informes, los gastos y la configuración, solo quien dirige",
]
# slug: (familia, nombre, frase, lo que hace, lo que falta, estado, pie de la captura)
P = {
    "peluqueria": ("Clínicas y centros", "Peluquería", "La agenda, la fórmula de cada color y la caja, en el mismo sitio.",
        ["Ficha con la fórmula de color de cada visita, comparable con las anteriores", "Caja táctil con servicios, productos y bonos",
         "Aviso cuando un producto baja del mínimo", "Comisiones del equipo"], [], ACTIVO, "La ficha de una clienta con sus fórmulas de color"),
    "estetica": ("Clínicas y centros", "Estética", "Cabinas, bonos y fotos del antes y el después, sin papeles sueltos.",
        ["Agenda por profesional y por cabina", "Fotos de antes y después, comparadas", "Contraindicaciones a la vista antes de empezar",
         "Consentimientos firmados en la tablet"], [], ACTIVO, "La comparación de dos fotos dibujadas para la demo"),
    "dental": ("Clínicas y centros", "Clínica dental", "Del odontograma al presupuesto firmado, sin pasar por el papel.",
        ["Odontograma por pieza y cara, con su historial", "El plan de tratamiento pasa a presupuesto", "Aceptación firmada en la tablet",
         "Alergias y anticoagulantes avisados en la cita"], [], ACTIVO, "El odontograma de un paciente inventado"),
    "fisio": ("Clínicas y centros", "Fisioterapia", "Se ve si el paciente mejora, y él se lleva sus ejercicios.",
        ["Escala de dolor en cada sesión y su evolución en una gráfica", "Planes de ejercicios para imprimir o mandar",
         "Agenda por fisioterapeuta y por box", "Consentimientos, también el de punción seca"], [], ACTIVO, "La historia clínica con la evolución del dolor"),
    "psicologia": ("Clínicas y centros", "Psicología", "Las notas de sesión son de quien las escribe. Ni la dirección las ve.",
        ["Notas confidenciales, solo para su terapeuta", "Sesiones por videollamada", "Tareas para casa, impresas o enviadas",
         "Consentimientos de menores"], [], ACTIVO, "La agenda de tres terapeutas"),
    "nutricion": ("Clínicas y centros", "Nutrición", "Mediciones, menús y revisiones en el mismo sitio.",
        ["Peso, grasa, músculo y perímetros en una gráfica", "Planes y menús para imprimir o mandar", "Consultas por videollamada",
         "Bonos de revisiones"], [], ACTIVO, "Las mediciones de un paciente inventado"),
    "fit": ("Clínicas y centros", "Gimnasio y estudio", "Las clases con sus plazas y las cuotas con su recibo.",
        ["Horario de clases con plazas, lista de espera y asistencia", "Reserva desde el móvil para los socios",
         "Cuotas mensuales y recibos devueltos", "Entrenamientos personales"],
        ["Probar con un banco el fichero de los recibos domiciliados", "Que las reservas de los socios funcionen fuera de la wifi del centro"], ACTIVO, "La semana de clases de un estudio inventado"),
    "veterinaria": ("Clínicas y centros", "Veterinaria", "Cada animal con su cartilla y su dueño avisado cuando toca vacuna.",
        ["Varios animales por cliente, con su historia", "Cartilla de vacunas con aviso de la siguiente", "Agenda por veterinario y quirófano",
         "Autorización de cirugía firmada en la tablet"], [], ACTIVO, "La ficha de un perro inventado"),
    "taller": ("Oficios", "Taller mecánico", "Cada coche en su columna y ninguna reparación sin el sí del cliente.",
        ["Tablero de órdenes por estado, con fotos", "Presupuesto por partes: el cliente acepta unas y otras no",
         "Averías ocultas, con la conformidad del cliente antes de repararlas", "Recambios pedidos desde la orden",
         "El mecánico apunta sus tiempos en la tablet"],
        ["Facturar a la aseguradora en un siniestro: está hecho y espera al asesor fiscal"], ACTIVO, "El tablero de un taller inventado"),
    "reformas": ("Oficios", "Reformas", "Del presupuesto por partidas a lo que de verdad ha costado la obra.",
        ["Banco de precios propio y presupuesto por capítulos, partidas y mediciones", "Certificaciones a origen que generan su factura",
         "Partes de trabajo con fotos y firma", "Coste real de cada obra frente a lo presupuestado", "Subcontratas y pedidos a proveedores"],
        ["Importar y exportar en formato BC3", "Presupuestos y facturas de proveedores con IA"], ACTIVO, "Las obras de una empresa inventada"),
    "alojamientos": ("Oficios", "Alojamientos", "Reservas, viajeros y limpiezas de unos pocos apartamentos o casas rurales.",
        ["Reservas por unidad, sin solapes", "Ficha de cada viajero y firma en la tablet", "Aviso de los dos plazos de 24 horas del registro de viajeros",
         "Limpieza con cada salida, con lista y fotos"],
        ["El envío automático de los partes al Ministerio del Interior: hoy se copian a mano",
         "Que las reservas de las plataformas entren solas: hoy se importan las fechas desde un archivo"], ACTIVO, "Las reservas de seis unidades inventadas"),
    "concesionario": ("Oficios", "Concesionario", "Lo que cuesta cada coche, hasta cuánto pujar y lo que deja al venderlo.",
        ["Puja máxima y margen de cada lote, con la cuenta entera", "Stock con gastos, días en casa y papeles que faltan",
         "Factura en régimen de bienes usados, con su libro registro", "Entrega, garantía y margen real de cada venta"],
        ["Que los socios lo den por bueno y lo activen", "Que los lotes entren solos desde las subastas: hoy se cargan de un archivo"],
        "Construido, sin activar", "El stock de un concesionario inventado"),
    "presupuestos": ("Empresas y autónomos", "Presupuestos", "Un presupuesto profesional, firmado en la pantalla y con su seguimiento.",
        ["Tarifas propias y líneas opcionales que elige el cliente", "PDF con el logotipo del negocio", "Aceptación con firma y copia para el cliente",
         "Aviso de los que esperan respuesta", "Por qué se pierden y cuántos se aceptan"],
        ["Pasar del presupuesto aceptado a la factura sin volver a teclear", "Que la IA prepare el borrador: está hecho y apagado"],
        ACTIVO, "Los presupuestos de una instaladora inventada"),
}


def pagina(slug, base):
    familia, nombre, frase, hace, falta, estado, pie = P[slug]
    e = html.escape
    hace = hace + (CENTRO if familia == "Clínicas y centros" else [])
    falta = falta + [VERIFACTU, LEGAL, PRUEBA]
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)  # noqa: E731
    cuerpo = f'''<main id="contenido">
<header class="cab-pagina">
    <div class="marco">
      <p class="estado"><i aria-hidden="true"></i>{e(estado)}</p>
      <h1 class="t-pagina">{e(nombre)}</h1>
      <p class="entradilla">{e(frase)}</p>
      <div class="acciones"><a class="enlace" href="programas.html">Ver todos los programas <span class="flecha" aria-hidden="true">→</span></a></div>
    </div>
  </header>
  <section class="seccion seccion-captura" aria-label="Captura">
    <div class="marco">
      <figure class="captura"><img src="img/programas/{slug}.webp" width="1440" height="900" alt="{e(pie)}, en el programa" decoding="async"><figcaption>{e(pie)}. Demo con datos inventados.</figcaption></figure>
    </div>
  </section>
  <section class="seccion" aria-labelledby="t-hace">
    <div class="marco dos-listas">
      <div><h2 id="t-hace" class="t-seccion">Lo que hace</h2><ul class="lista-simple">{li(hace)}</ul></div>
      <div><h2 class="t-seccion">Lo que falta</h2><ul class="lista-simple">{li(falta)}</ul></div>
    </div>
  </section>
  <section class="seccion cierre" aria-labelledby="t-cierre">
    <div class="marco">
      <h2 id="t-cierre" class="t-pagina">¿Queréis verlo?</h2>
      <p class="entradilla">Todavía no se vende. Os lo enseñamos con su demo y nos decís qué cambiaríais.</p>
      <div class="acciones"><a class="boton" href="contacto.html?interes=demo">Pedir una demostración</a></div>
    </div>
  </section>
</main>'''
    s = re.sub(r'<main id="contenido">.*?</main>', lambda m: cuerpo, base, count=1, flags=re.S)
    s = re.sub(r"<title>.*?</title>", f"<title>{e(nombre)}, programa de gestión | Esclusa</title>", s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(frase)} En pruebas, con datos inventados.">', s, count=1)
    return re.sub(r'<meta name="claude:search"[^>]*>\n', "", s)


def main():
    lista = AQUI / "programas.html"
    base = lista.read_text(encoding="utf-8")
    por_nombre = {v[1]: k for k, v in P.items()} | {"Dental": "dental", "Gimnasios y estudios": "fit", "Taller": "taller"}
    base = re.sub(r"<li>(?:<a href=\"programa-[a-z]+\.html\">)?([^<]+)(?:</a>)?</li>",
                  lambda m: f'<li><a href="programa-{por_nombre[m[1]]}.html">{m[1]}</a></li>' if m[1] in por_nombre else m[0], base)
    lista.write_text(base, encoding="utf-8")
    for slug in P:
        (AQUI / f"programa-{slug}.html").write_text(pagina(slug, base), encoding="utf-8")
    print(len(P), "páginas de programas")


if __name__ == "__main__":
    main()
