"""Agente Planificador: reparte tus horas libres entre todo lo que tienes pendiente.

La planificación se calcula con CÓDIGO, no con IA, porque es un problema clásico de
organización industrial (secuenciar trabajos con fecha de entrega y capacidad
limitada) y el código no se equivoca sumando horas ni con el calendario.

Algoritmo: "primero lo que vence antes" (EDF, Earliest Deadline First)
  1. Se crea una lista de tareas: estudiar cada tema pendiente, preparar cada
     entrega y examen, y repasar cada laguna que ha detectado el Profe.
  2. Cada tarea tiene horas y una fecha límite. Los temas deben estar estudiados
     antes de las entregas que los usan, y en orden (tema 1 antes que el 2).
  3. Día a día, se llena tu disponibilidad con las tareas que vencen antes.
     Para no pasar 4 horas seguidas con lo mismo, cada tarea tiene un máximo de
     horas por día (bloque_maximo_horas); si sobra tiempo, se reparte después.
  4. Si una tarea acabaría después de su fecha límite, se genera un aviso.

La IA solo interviene, si se lo pides (--explicar), para explicar el plan en
lenguaje humano y darte consejos.
"""

import tomllib
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from ..almacen import Almacen
from ..estado import trabajando
from ..llm import ClienteIA
from ..modelos import Bloque, Calendario, ExplicacionPlan, Plan, Progreso, Temario

DIAS_SEMANA = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]  # claves del .toml
NOMBRES_DIA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]  # para mostrar
PRIORIDAD = {"repaso": 0, "estudio": 1, "examen": 2, "entrega": 2}  # desempate si vencen el mismo día
HORAS_MINIMAS = 0.25  # no se crean bloques de menos de 15 minutos
SIN_FECHA_DIAS = 60  # temas sin entrega asociada: plazo orientativo de 2 meses


@dataclass
class Disponibilidad:
    horas: dict[int, float]  # día de la semana (0 = lunes) -> horas
    bloque_maximo: float = 1.5
    margen_dias: int = 1
    dias_libres: set[date] = field(default_factory=set)

    def horas_del_dia(self, dia: date) -> float:
        return 0.0 if dia in self.dias_libres else self.horas.get(dia.weekday(), 0.0)


def cargar_disponibilidad(ruta: Path) -> Disponibilidad:
    datos = tomllib.loads(ruta.read_text(encoding="utf-8"))
    opciones = datos.get("opciones", {})
    return Disponibilidad(
        horas={i: float(datos["horas"].get(nombre, 0)) for i, nombre in enumerate(DIAS_SEMANA)},
        bloque_maximo=float(opciones.get("bloque_maximo_horas", 1.5)),
        margen_dias=int(opciones.get("margen_dias_entrega", 1)),
        dias_libres={date.fromisoformat(d) for d in opciones.get("dias_libres", [])},
    )


@dataclass
class Tarea:
    asignatura: str
    tipo: str  # estudio | entrega | examen | repaso
    descripcion: str
    horas: float
    fecha_limite: date  # cuándo debería estar terminada (con margen)
    restante: float = 0.0

    def __post_init__(self):
        self.restante = self.horas

    def clave(self):
        return (self.fecha_limite, PRIORIDAD[self.tipo])


@dataclass
class DatosAsignatura:
    nombre: str
    calendario: Calendario | None
    temario: Temario | None
    progreso: Progreso


def cargar_todo(almacen: Almacen) -> list[DatosAsignatura]:
    return [
        DatosAsignatura(a, almacen.calendario(a), almacen.temario(a), almacen.progreso(a))
        for a in almacen.asignaturas_con_datos()
    ]


def crear_tareas(asignaturas: list[DatosAsignatura], hoy: date, disp: Disponibilidad) -> tuple[list[Tarea], list[str]]:
    """Paso 1 y 2 del algoritmo: convierte entregas, temas y lagunas en tareas con plazo."""
    tareas: list[Tarea] = []
    avisos: list[str] = []
    margen = timedelta(days=disp.margen_dias)

    for a in asignaturas:
        entregas = a.calendario.entregas if a.calendario else []
        pendientes = [e for e in entregas if e.id not in a.progreso.entregadas]

        for e in pendientes:
            if e.fecha < hoy:
                avisos.append(f"VENCIDA: {a.nombre} · {e.titulo} ({e.fecha:%d/%m}). Si ya la entregaste, márcala con 'estudio entregada'.")
                continue
            limite = max(e.fecha - margen, hoy)
            tipo = "examen" if e.tipo == "examen" else "entrega"
            verbo = "Repaso para" if tipo == "examen" else "Preparar"
            tareas.append(Tarea(a.nombre, tipo, f"{verbo}: {e.titulo}", e.horas_estimadas, limite))

        # Temas pendientes: deben estudiarse antes de la primera entrega que los necesita
        if a.temario:
            futuras = [e for e in pendientes if e.fecha >= hoy]
            fin_curso = max((e.fecha for e in futuras), default=hoy + timedelta(days=SIN_FECHA_DIAS))
            limites: dict[int, date] = {}
            for t in a.temario.temas:
                usan_el_tema = [e.fecha for e in futuras if t.numero in e.temas]
                limites[t.numero] = max(min(usan_el_tema, default=fin_curso) - margen - timedelta(days=1), hoy)
            # Orden lógico: el tema N no puede tener un plazo posterior al del tema N+1
            numeros = sorted(limites)
            for actual, siguiente in zip(reversed(numeros[:-1]), reversed(numeros[1:])):
                limites[actual] = min(limites[actual], limites[siguiente])
            for t in a.temario.temas:
                if t.numero not in a.progreso.estudiados:
                    tareas.append(Tarea(a.nombre, "estudio", f"Estudiar tema {t.numero}: {t.titulo}",
                                        t.horas_estudio_estimadas, limites[t.numero]))

        # Lagunas detectadas por el Profe: repaso corto y pronto
        for laguna in a.progreso.lagunas:
            tareas.append(Tarea(a.nombre, "repaso", f"Repasar (tema {laguna.tema}): {laguna.concepto}",
                                0.5, hoy + timedelta(days=3)))

    return tareas, avisos


def repartir(tareas: list[Tarea], disp: Disponibilidad, hoy: date, max_dias: int = 365) -> tuple[list[Bloque], list[str]]:
    """Paso 3 y 4: llena cada día con las tareas que vencen antes."""
    pendientes = sorted(tareas, key=Tarea.clave)
    bloques: list[Bloque] = []
    terminada: dict[int, date] = {}
    dia = hoy

    while pendientes and dia <= hoy + timedelta(days=max_dias):
        capacidad = disp.horas_del_dia(dia)
        horas_hoy: dict[int, float] = {}
        # Primera vuelta: como mucho un bloque por tarea. Segunda: lo que sobre, por urgencia.
        for limite_por_tarea in (disp.bloque_maximo, float("inf")):
            for t in pendientes:
                if capacidad < HORAS_MINIMAS:
                    break
                ya = horas_hoy.get(id(t), 0.0)
                h = min(t.restante, capacidad, limite_por_tarea - ya)
                if h < HORAS_MINIMAS and h < t.restante:
                    continue
                if h <= 0:
                    continue
                horas_hoy[id(t)] = ya + h
                t.restante -= h
                capacidad -= h
        for t in pendientes:
            if id(t) in horas_hoy:
                bloques.append(Bloque(fecha=dia, asignatura=t.asignatura, tipo=t.tipo, descripcion=t.descripcion,
                                      horas=round(horas_hoy[id(t)], 2), fecha_limite=t.fecha_limite))
            if t.restante <= 1e-9:
                terminada[id(t)] = dia
        pendientes = [t for t in pendientes if t.restante > 1e-9]
        dia += timedelta(days=1)

    avisos = []
    for t in sorted(tareas, key=Tarea.clave):
        fin = terminada.get(id(t))
        if fin is None:
            avisos.append(f"SIN HUECO: {t.asignatura} · {t.descripcion}: no cabe en tu disponibilidad.")
        elif fin > t.fecha_limite:
            avisos.append(f"RIESGO: {t.asignatura} · {t.descripcion}: acabarías el {fin:%d/%m}, "
                          f"después del plazo recomendado ({t.fecha_limite:%d/%m}). Añade horas o prioriza.")
    return bloques, avisos


def planificar(almacen: Almacen, disp: Disponibilidad, hoy: date | None = None) -> Plan:
    hoy = hoy or date.today()
    with trabajando(almacen.datos, "planificador", "planificando"):
        tareas, avisos = crear_tareas(cargar_todo(almacen), hoy, disp)
        bloques, avisos_reparto = repartir(tareas, disp, hoy)
        plan = Plan(generado=hoy, bloques=bloques, avisos=avisos + avisos_reparto)
    (almacen.datos / "plan.json").parent.mkdir(parents=True, exist_ok=True)
    (almacen.datos / "plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    return plan


def bloques_entre(plan: Plan, desde: date, dias: int) -> list[Bloque]:
    hasta = desde + timedelta(days=dias - 1)
    return [b for b in plan.bloques if desde <= b.fecha <= hasta]


def como_texto(plan: Plan, desde: date, dias: int) -> str:
    """El plan en formato legible (también es Markdown válido)."""
    lineas = []
    dia_actual = None
    for b in bloques_entre(plan, desde, dias):
        if b.fecha != dia_actual:
            dia_actual = b.fecha
            total = sum(x.horas for x in plan.bloques if x.fecha == b.fecha)
            lineas.append(f"\n### {NOMBRES_DIA[b.fecha.weekday()].capitalize()} {b.fecha:%d/%m} ({total:g} h)")
        lineas.append(f"- {b.horas:g} h · {b.asignatura} · {b.descripcion} (antes del {b.fecha_limite:%d/%m})")
    if not lineas:
        lineas.append("No hay nada planificado en estos días.")
    if plan.avisos:
        lineas.append("\n### Avisos")
        lineas += [f"- {a}" for a in plan.avisos]
    return "\n".join(lineas).strip()


SISTEMA_EXPLICAR = """Eres el Agente Planificador de un sistema que ayuda a una estudiante de Ingeniería
de Organización Industrial que estudia a distancia y trabaja a media jornada. Recibes un plan de estudio
ya calculado (no lo cambies) y lo explicas: qué es prioritario esta semana y por qué, y consejos prácticos
y concretos. Tono cercano y motivador, sin exagerar. Responde en español."""


def explicar(plan: Plan, hoy: date, ia: ClienteIA, almacen: Almacen) -> ExplicacionPlan:
    with trabajando(almacen.datos, "planificador", "planificando", "explicando el plan"):
        return ia.pedir(
            agente="planificador",
            sistema=SISTEMA_EXPLICAR,
            mensaje=f"Hoy es {NOMBRES_DIA[hoy.weekday()]} {hoy:%d/%m/%Y}. Plan de los próximos 7 días:\n\n{como_texto(plan, hoy, 7)}",
            formato=ExplicacionPlan,
            max_tokens=4000,
        )
