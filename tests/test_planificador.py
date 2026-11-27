from datetime import date, timedelta

from conftest import calendario, entrega, tema, temario

from estudio.agentes.planificador import (DatosAsignatura, Disponibilidad, Tarea, crear_tareas,
                                          planificar, repartir)
from estudio.almacen import Almacen
from estudio.modelos import Laguna, Progreso

LUNES = date(2026, 11, 30)


def disp(horas_dia: float = 2, **kw) -> Disponibilidad:
    return Disponibilidad(horas={i: horas_dia for i in range(7)}, **kw)


def test_primero_lo_que_vence_antes():
    tareas = [
        Tarea("A", "entrega", "tarde", 2, LUNES + timedelta(days=10)),
        Tarea("B", "entrega", "pronto", 2, LUNES + timedelta(days=2)),
    ]
    bloques, avisos = repartir(tareas, disp(horas_dia=2, bloque_maximo=2), LUNES)
    assert bloques[0].descripcion == "pronto"
    assert bloques[0].fecha == LUNES
    assert avisos == []


def test_nunca_supera_las_horas_del_dia():
    tareas = [Tarea("A", "estudio", f"t{i}", 3, LUNES + timedelta(days=20)) for i in range(5)]
    bloques, _ = repartir(tareas, disp(horas_dia=2.5), LUNES)
    por_dia: dict[date, float] = {}
    for b in bloques:
        por_dia[b.fecha] = por_dia.get(b.fecha, 0) + b.horas
    assert max(por_dia.values()) <= 2.5 + 1e-9
    assert sum(b.horas for b in bloques) == 15  # se reparte todo el trabajo


def test_avisa_si_no_da_tiempo():
    tareas = [Tarea("A", "entrega", "imposible", 10, LUNES + timedelta(days=1))]
    _, avisos = repartir(tareas, disp(horas_dia=2), LUNES)
    assert any("RIESGO" in a for a in avisos)


def test_respeta_dias_libres():
    tareas = [Tarea("A", "estudio", "t", 2, LUNES + timedelta(days=5))]
    bloques, _ = repartir(tareas, disp(horas_dia=2, dias_libres={LUNES}), LUNES)
    assert all(b.fecha != LUNES for b in bloques)


def test_temas_antes_de_la_entrega_y_en_orden():
    asig = DatosAsignatura(
        "Mates",
        calendario("Mates", [entrega("tarea", LUNES + timedelta(days=10), temas=[1]),
                             entrega("examen", LUNES + timedelta(days=40), temas=[1, 2], tipo="examen")]),
        temario("Mates", [tema(1), tema(2)]),
        Progreso(),
    )
    tareas, _ = crear_tareas([asig], LUNES, disp(margen_dias=1))
    limites = {t.descripcion: t.fecha_limite for t in tareas}
    # El tema 1 se necesita para la tarea: debe estar antes de empezar a prepararla
    assert limites["Estudiar tema 1: Tema 1"] < limites["Preparar: tarea"]
    assert limites["Estudiar tema 1: Tema 1"] <= limites["Estudiar tema 2: Tema 2"]


def test_no_planifica_lo_ya_hecho_y_avisa_de_vencidas():
    asig = DatosAsignatura(
        "Mates",
        calendario("Mates", [entrega("hecha", LUNES + timedelta(days=5), []),
                             entrega("vencida", LUNES - timedelta(days=2), [])]),
        temario("Mates", [tema(1)]),
        Progreso(estudiados=[1], entregadas=["hecha"]),
    )
    tareas, avisos = crear_tareas([asig], LUNES, disp())
    assert tareas == []
    assert any("VENCIDA" in a and "vencida" in a for a in avisos)


def test_las_lagunas_del_profe_se_convierten_en_repasos():
    asig = DatosAsignatura("Mates", None, temario("Mates", [tema(1)]),
                           Progreso(estudiados=[1], lagunas=[Laguna(tema=1, concepto="Derivadas", que_repasar="...")]))
    tareas, _ = crear_tareas([asig], LUNES, disp())
    repasos = [t for t in tareas if t.tipo == "repaso"]
    assert len(repasos) == 1 and "Derivadas" in repasos[0].descripcion


def test_plan_completo_con_los_datos_de_ejemplo(rutas_ejemplo):
    plan = planificar(Almacen(rutas_ejemplo.datos), disp(horas_dia=2.5), date(2026, 12, 1))
    assert plan.bloques
    assert (rutas_ejemplo.datos / "plan.json").exists()
    asignaturas = {b.asignatura for b in plan.bloques}
    assert asignaturas == {"Gestión de Inventarios (ejemplo)", "Estadística Industrial (ejemplo)"}
