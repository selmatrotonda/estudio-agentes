"""Orquestador: coordina a los agentes en una sesión de práctica.

    Profe crea ejercicios  →  Alumno (o tú) responde  →  Profe corrige
                                                            │
                     progreso.json (lagunas)  ◄─────────────┘
                              │
                              ▼
                 el Planificador añade repasos al plan

El orden lo decide este código, no la IA: así el flujo es predecible y fácil de
depurar. Cada agente solo recibe la información que necesita.
"""

import json
from datetime import datetime
from typing import Callable

from .agentes import alumno, campus, profe
from .almacen import Almacen
from .config import Rutas
from .estado import trabajando
from .llm import ClienteIA
from .modelos import Correccion, EjercicioParaAlumno, Examen, HojaRespuestas

# Función que recibe los enunciados y devuelve las respuestas (para cuando respondes tú)
Responder = Callable[[list[EjercicioParaAlumno]], HojaRespuestas]


def sesion_practica(asignatura: str, numero_tema: int, rutas: Rutas, ia: ClienteIA,
                    cuantos: int = 5, responder: Responder | None = None) -> tuple[Examen, HojaRespuestas, Correccion]:
    almacen = Almacen(rutas.datos)
    temario = almacen.temario(asignatura)
    if temario is None:
        raise ValueError(f"Aún no hay temario de {asignatura}. Ejecuta primero: estudio campus \"{asignatura}\"")
    tema = next((t for t in temario.temas if t.numero == numero_tema), None)
    if tema is None:
        raise ValueError(f"{asignatura} no tiene tema {numero_tema}.")
    progreso = almacen.progreso(asignatura)
    if numero_tema not in progreso.estudiados:
        raise alumno.TemaNoEstudiado(
            f"El tema {numero_tema} no está marcado como estudiado. Solo se practica lo que ya has estudiado: "
            f"estudio estudiado \"{asignatura}\" {numero_tema}"
        )

    texto = campus.texto_del_tema(asignatura, numero_tema, rutas)
    lagunas_previas = [l for l in progreso.lagunas if l.tema == numero_tema]

    with trabajando(rutas.datos, "profe", "preparando ejercicios", f"{asignatura} · tema {numero_tema}"):
        examen = profe.crear_ejercicios(ia, asignatura, tema, texto, cuantos, lagunas_previas)

    if responder is not None:
        hoja = responder(alumno.sin_soluciones(examen))
    else:
        with trabajando(rutas.datos, "alumno", "haciendo ejercicios", f"{asignatura} · tema {numero_tema}"):
            hoja = alumno.resolver(ia, temario, progreso.estudiados, examen)

    with trabajando(rutas.datos, "profe", "corrigiendo", f"{asignatura} · tema {numero_tema}"):
        correccion = profe.corregir(ia, tema, examen, hoja)

    # Las lagunas de este tema se sustituyen por las de la última corrección:
    # si ya no fallas un concepto, deja de aparecer en el plan.
    progreso.lagunas = [l for l in progreso.lagunas if l.tema != numero_tema] + correccion.lagunas
    almacen.guardar_progreso(asignatura, progreso)

    sesion = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "asignatura": asignatura,
        "tema": numero_tema,
        "quien_responde": "yo" if responder else "alumno",
        "examen": examen.model_dump(),
        "respuestas": hoja.model_dump(),
        "correccion": correccion.model_dump(),
    }
    carpeta = almacen.carpeta(asignatura) / "practicas"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{datetime.now():%Y%m%d-%H%M%S}-tema{numero_tema}.json").write_text(
        json.dumps(sesion, ensure_ascii=False, indent=2), encoding="utf-8")
    return examen, hoja, correccion
