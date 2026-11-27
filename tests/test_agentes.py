"""Pruebas de los agentes con una IA falsa: comprueban QUÉ información recibe cada uno."""

from pathlib import Path

import pytest
from conftest import IAFalsa, calendario, entrega, tema, temario

from estudio import pdfs
from estudio.agentes import alumno, campus
from estudio.almacen import Almacen
from estudio.modelos import (Calendario, Correccion, Ejercicio, Examen, HojaRespuestas, Laguna,
                             NotaEjercicio, Progreso, Respuesta, Temario)
from estudio.orquestador import sesion_practica

EXAMEN = Examen(ejercicios=[Ejercicio(numero=1, tipo="teoria", enunciado="¿Qué es X?",
                                      solucion_referencia="SOLUCION_SECRETA", criterios=["define X"])])
HOJA = HojaRespuestas(respuestas=[Respuesta(numero=1, respuesta="X es...", confianza="media")])
CORRECCION = Correccion(notas=[NotaEjercicio(numero=1, puntuacion=4, comentario="Incompleta")],
                        lagunas=[Laguna(tema=99, concepto="Definición de X", que_repasar="Página 3")],
                        resumen="Repasa X.")


def test_el_alumno_solo_conoce_los_temas_estudiados():
    t = temario("Mates", [tema(1), tema(2), tema(3)])
    saber = alumno.conocimiento(t, estudiados=[1, 3])
    assert "Tema 1" in saber and "Tema 3" in saber
    assert "Tema 2" not in saber


def test_el_alumno_nunca_ve_las_soluciones():
    for ejercicio in alumno.sin_soluciones(EXAMEN):
        assert "solucion" not in ejercicio.model_dump()
    ia = IAFalsa({HojaRespuestas: HOJA})
    alumno.resolver(ia, temario("Mates", [tema(1)]), [1], EXAMEN)
    assert "SOLUCION_SECRETA" not in ia.llamadas[0]["mensaje"]


def _preparar_asignatura(rutas, estudiados):
    almacen = Almacen(rutas.datos)
    almacen.guardar_temario("Mates", temario("Mates", [tema(1), tema(2)]))
    almacen.guardar_progreso("Mates", Progreso(estudiados=estudiados))
    return almacen


def test_sesion_practica_completa_guarda_lagunas(rutas):
    almacen = _preparar_asignatura(rutas, estudiados=[1])
    ia = IAFalsa({Examen: EXAMEN, HojaRespuestas: HOJA, Correccion: CORRECCION})
    sesion_practica("Mates", 1, rutas, ia)
    assert [l["agente"] for l in ia.llamadas] == ["profe", "alumno", "profe"]
    lagunas = almacen.progreso("Mates").lagunas
    assert len(lagunas) == 1 and lagunas[0].tema == 1  # el tema se corrige al practicado
    assert list((almacen.carpeta("Mates") / "practicas").glob("*.json"))


def test_no_se_practica_un_tema_no_estudiado(rutas):
    _preparar_asignatura(rutas, estudiados=[1])
    ia = IAFalsa({})
    with pytest.raises(alumno.TemaNoEstudiado):
        sesion_practica("Mates", 2, rutas, ia)
    assert ia.llamadas == []  # ni siquiera se llama a la IA


def test_los_documentos_evaluables_nunca_llegan_al_profe_ni_al_alumno(rutas, monkeypatch):
    """Garantía ética: los enunciados de actividades solo los ve el Agente Campus."""
    base = rutas.materiales / "Mates"
    for carpeta in ("manual", "evaluables"):
        (base / carpeta).mkdir(parents=True)
        (base / carpeta / "doc.pdf").write_bytes(b"")
    monkeypatch.setattr(pdfs, "extraer_paginas",
                        lambda ruta, cache=None: ["ENUNCIADO_EVALUABLE"] if Path(ruta).parent.name == "evaluables" else ["contenido del manual"])
    almacen = Almacen(rutas.datos)
    t = tema(1).model_copy(update={"pagina_inicio": 1, "pagina_fin": 1})
    almacen.guardar_temario("Mates", Temario(asignatura="Mates", temas=[t]))
    almacen.guardar_progreso("Mates", Progreso(estudiados=[1]))

    ia = IAFalsa({Examen: EXAMEN, HojaRespuestas: HOJA, Correccion: CORRECCION})
    sesion_practica("Mates", 1, rutas, ia)
    for llamada in ia.llamadas:
        assert "ENUNCIADO_EVALUABLE" not in llamada["mensaje"]
    assert "contenido del manual" in ia.llamadas[0]["mensaje"]  # el Profe sí usa el manual


def test_campus_lee_guias_y_manual_y_guarda(rutas, monkeypatch):
    base = rutas.materiales / "Mates"
    for carpeta in ("guias", "manual", "evaluables", "otros"):
        (base / carpeta).mkdir(parents=True)
        (base / carpeta / f"{carpeta}.pdf").write_bytes(b"")
    monkeypatch.setattr(pdfs, "extraer_paginas", lambda ruta, cache=None: [f"texto de {Path(ruta).stem}"])
    cal = calendario("otro nombre", [entrega("t1", __import__("datetime").date(2027, 1, 10), [1])])
    tem = temario("otro nombre", [tema(1)])
    ia = IAFalsa({Calendario: cal, Temario: tem})

    campus.leer_asignatura("Mates", rutas, ia)

    mensaje_calendario, mensaje_temario = ia.llamadas[0]["mensaje"], ia.llamadas[1]["mensaje"]
    assert "texto de guias" in mensaje_calendario and "texto de evaluables" in mensaje_calendario
    assert "texto de otros" not in mensaje_calendario
    assert "texto de manual" in mensaje_temario and "texto de evaluables" not in mensaje_temario
    guardado = Almacen(rutas.datos).calendario("Mates")
    assert guardado.asignatura == "Mates"  # se usa el nombre de la carpeta
