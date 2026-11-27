from pathlib import Path

from pypdf import PdfWriter

from estudio import pdfs


def test_clasifica_por_carpeta():
    assert pdfs.clasificar(Path("guias/cualquier.pdf")) == "guia"
    assert pdfs.clasificar(Path("manual/11GIOI_nueva_imagen.pdf")) == "manual"
    assert pdfs.clasificar(Path("evaluables/tarea2.pdf")) == "evaluable"
    assert pdfs.clasificar(Path("otros/sesion1.pdf")) == "otro"


def test_sin_carpeta_adivina_y_ante_la_duda_es_evaluable():
    assert pdfs.clasificar(Path("Guía docente.pdf")) == "guia"
    assert pdfs.clasificar(Path("Manual de la asignatura.pdf")) == "manual"
    # "Guía de la actividad" habla de algo evaluable: gana lo evaluable (lo más seguro)
    assert pdfs.clasificar(Path("Guía de la actividad 2.pdf")) == "evaluable"
    assert pdfs.clasificar(Path("Actividades y Evaluación Final/enunciado.pdf")) == "evaluable"


def test_lista_asignaturas_y_documentos(tmp_path):
    for ruta in ("Mates/guias/guia.pdf", "Mates/manual/manual.pdf", "Fisica/evaluables/tarea.pdf"):
        fichero = tmp_path / ruta
        fichero.parent.mkdir(parents=True, exist_ok=True)
        escritor = PdfWriter()
        escritor.add_blank_page(width=200, height=200)
        escritor.write(fichero)
    assert pdfs.asignaturas(tmp_path) == ["Fisica", "Mates"]
    tipos = {d.nombre: d.tipo for d in pdfs.documentos(tmp_path, "Mates")}
    assert tipos == {"guia.pdf": "guia", "manual.pdf": "manual"}
    # Extrae el texto y lo guarda en caché
    paginas = pdfs.extraer_paginas(tmp_path / "Mates/guias/guia.pdf", tmp_path / "cache")
    assert paginas == [""]
    assert (tmp_path / "cache" / "guia.json").exists()


def test_marca_numeros_de_pagina():
    texto = pdfs.con_numeros_de_pagina(["uno", "dos", "tres"], desde=2, hasta=3)
    assert texto == "[Página 2]\ndos\n\n[Página 3]\ntres"
