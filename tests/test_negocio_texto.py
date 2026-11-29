"""Conversión de los archivos de negocio/ a texto para el cerebro (D-039)."""
import importlib.util
import os
import zipfile

import pytest

RUTA = os.path.join(os.path.dirname(__file__), "..", "tools", "negocio_texto.py")
spec = importlib.util.spec_from_file_location("negocio_texto", RUTA)
nt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nt)

CT = '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'
M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def xlsx(path, celdas, textos):
    filas = {}
    for ref, xml in celdas:
        filas.setdefault(int("".join(c for c in ref if c.isdigit())), []).append(xml)
    hoja = f'<worksheet xmlns="{M}"><sheetData>' + "".join(
        f'<row r="{r}">{"".join(c)}</row>' for r, c in sorted(filas.items())) + "</sheetData></worksheet>"
    sst = f'<sst xmlns="{M}">' + "".join(f"<si><t>{t}</t></si>" for t in textos) + "</sst>"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{M}" xmlns:r="{R}">'
                   '<sheets><sheet name="Caja" sheetId="1" r:id="rId1"/></sheets>'
                   f'<definedNames><definedName name="Tarifa">Caja!$B$2</definedName></definedNames></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", sst)
        z.writestr("xl/worksheets/sheet1.xml", hoja)


def docx(path, parrafos):
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in parrafos)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')


@pytest.fixture
def raiz(tmp_path, monkeypatch):
    (tmp_path / "negocio" / "finanzas").mkdir(parents=True)
    monkeypatch.setattr(nt, "ROOT", str(tmp_path))
    return tmp_path


def test_excel_con_valores_formulas_y_nombres(raiz):
    p = raiz / "negocio" / "finanzas" / "plan.xlsx"
    xlsx(p, [("A1", '<c r="A1" t="s"><v>0</v></c>'), ("B1", '<c r="B1" t="s"><v>1</v></c>'),
             ("A2", '<c r="A2" t="s"><v>2</v></c>'), ("B2", '<c r="B2"><v>650000000</v></c>'),
             ("B3", '<c r="B3"><f>B2*1.21</f><v>786500000</v></c>')], ["Concepto", "Importe", "Ventas"])
    assert nt.main() == 0
    md = (raiz / "negocio" / "_texto" / "negocio" / "finanzas" / "plan.xlsx.md").read_text(encoding="utf-8")
    assert "Hoja «Caja»" in md and "Ventas" in md and "650000000" in md  # un importe no es un teléfono
    assert "`B3` = `B2*1.21`" in md and "`Tarifa`" in md
    assert "](../../../finanzas/plan.xlsx)" in md
    assert nt.main(check=True) == 0


def test_datos_personales_paran_la_conversion(raiz, capsys):
    p = raiz / "negocio" / "finanzas" / "contactos.xlsx"
    celdas = [("A1", '<c r="A1" t="s"><v>0</v></c>'), ("A2", '<c r="A2" t="s"><v>1</v></c>')]
    xlsx(p, celdas, ["Contacto", "ana.perez@ejemplo.es 612 345 678"])
    assert nt.main() == 1
    err = capsys.readouterr().err
    assert "correo electrónico" in err and "teléfono" in err
    assert not (raiz / "negocio" / "_texto" / "negocio" / "finanzas" / "contactos.xlsx.md").exists()


@pytest.mark.parametrize("texto", ["DNI 12345678Z", "NIE X1234567L", "IBAN ES91 2100 0418 4502 0005 1332"])
def test_documentos_de_identidad_y_cuentas(raiz, texto):
    docx(raiz / "negocio" / "nota.docx", ["Propuesta", texto])
    assert nt.main() == 1


def test_word_y_desactualizado(raiz):
    docx(raiz / "negocio" / "guion.docx", ["Guion de llamada", "Importe 650.000.000 €"])
    assert nt.main(check=True) == 1  # aún no generado
    assert nt.main() == 0
    md = (raiz / "negocio" / "_texto" / "negocio" / "guion.docx.md").read_text(encoding="utf-8")
    assert "Guion de llamada" in md
    os.remove(raiz / "negocio" / "guion.docx")
    assert nt.main(check=True) == 1  # sobra el texto del borrado
    assert nt.main() == 0 and not (raiz / "negocio" / "_texto" / "negocio" / "guion.docx.md").exists()


def test_formato_no_legible_deja_aviso(raiz):
    (raiz / "negocio" / "informe.pdf").write_bytes(b"%PDF-1.4")
    assert nt.main() == 0
    md = (raiz / "negocio" / "_texto" / "negocio" / "informe.pdf.md").read_text(encoding="utf-8")
    assert "no se puede leer" in md
