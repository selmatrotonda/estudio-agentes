"""Pruebas de los comandos que no gastan tokens, sobre una copia de los datos de ejemplo."""

from estudio.almacen import Almacen
from estudio.cli import main


def ejecutar(rutas, *args):
    return main(["--datos", str(rutas.datos), "--materiales", str(rutas.materiales),
                 "--disponibilidad", str(rutas.disponibilidad), "--hoy", "2026-12-01", *args])


def test_plan_y_hoy(rutas_ejemplo, capsys):
    assert ejecutar(rutas_ejemplo, "plan", "--dias", "3") == 0
    salida = capsys.readouterr().out
    assert "Martes 01/12" in salida
    assert (rutas_ejemplo.datos / "plan.md").exists()
    assert ejecutar(rutas_ejemplo, "hoy") == 0


def test_marcar_estudiado_y_entregada(rutas_ejemplo, capsys):
    assert ejecutar(rutas_ejemplo, "estudiado", "inventarios", "2", "3") == 0
    assert ejecutar(rutas_ejemplo, "entregada", "inventarios", "act-1") == 0
    progreso = Almacen(rutas_ejemplo.datos).progreso("Gestión de Inventarios (ejemplo)")
    assert progreso.estudiados == [1, 2, 3]
    assert progreso.entregadas == ["act-1"]
    capsys.readouterr()  # vaciamos lo impreso hasta ahora
    assert ejecutar(rutas_ejemplo, "entregas") == 0
    pendientes = capsys.readouterr().out
    assert "act-2" in pendientes and "act-1" not in pendientes


def test_asignatura_ambigua_da_error_claro(rutas_ejemplo, capsys):
    assert ejecutar(rutas_ejemplo, "temas", "ejemplo") == 1
    assert "varias asignaturas" in capsys.readouterr().err


def test_practicar_tema_no_estudiado_da_error_sin_llamar_a_la_ia(rutas_ejemplo, capsys):
    assert ejecutar(rutas_ejemplo, "practicar", "inventarios", "4") == 1
    assert "no está marcado como estudiado" in capsys.readouterr().err
