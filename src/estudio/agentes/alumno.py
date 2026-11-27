"""Agente Alumno: tu "gemelo" de estudio.

Solo sabe lo que tú has marcado como estudiado. Su "memoria" se construye en
`conocimiento()` a partir del resumen y los conceptos clave de esos temas, y nada
más: no ve el manual completo, ni los temas pendientes, ni las soluciones del
Profe, ni los enunciados de actividades evaluables.

Así sus fallos se parecen a los de alguien que acaba de estudiar esos temas, y
el Profe puede detectar qué conceptos quedan flojos.

Si prefieres responder tú misma (lo más útil para aprender), usa `--yo` en el
comando practicar: entonces el Alumno no interviene.
"""

from ..llm import ClienteIA
from ..modelos import EjercicioParaAlumno, Examen, HojaRespuestas, Temario

SISTEMA = """Eres el Agente Alumno: el gemelo de estudio de una estudiante de Ingeniería de Organización
Industrial. Resuelves ejercicios de práctica como lo haría ella.

Reglas MUY importantes:
- Solo sabes lo que aparece en "Lo que he estudiado". No uses ningún otro conocimiento: si algo no
  está ahí, razona como lo haría alguien que no lo ha estudiado (puedes equivocarte o dejarlo a medias).
- Responde con tus palabras, mostrando el razonamiento en los problemas.
- Indica tu confianza en cada respuesta (alta, media o baja) con sinceridad.
- Esto es práctica personal: no generas trabajos para entregar."""


class TemaNoEstudiado(Exception):
    pass


def conocimiento(temario: Temario, estudiados: list[int]) -> str:
    """Lo único que sabe el Alumno: resumen y conceptos de los temas estudiados."""
    partes = [
        f"Tema {t.numero}: {t.titulo}\n{t.resumen}\nConceptos: {', '.join(t.conceptos_clave)}"
        for t in temario.temas
        if t.numero in estudiados
    ]
    return "\n\n".join(partes)


def sin_soluciones(examen: Examen) -> list[EjercicioParaAlumno]:
    """Quita soluciones y criterios: el Alumno solo ve los enunciados."""
    return [EjercicioParaAlumno(numero=e.numero, tipo=e.tipo, enunciado=e.enunciado) for e in examen.ejercicios]


def resolver(ia: ClienteIA, temario: Temario, estudiados: list[int], examen: Examen) -> HojaRespuestas:
    if not estudiados:
        raise TemaNoEstudiado("El Alumno aún no ha estudiado ningún tema.")
    enunciados = "\n\n".join(f"## Ejercicio {e.numero} ({e.tipo})\n{e.enunciado}" for e in sin_soluciones(examen))
    return ia.pedir(
        agente="alumno",
        sistema=SISTEMA,
        mensaje=f"# Lo que he estudiado\n{conocimiento(temario, estudiados)}\n\n# Ejercicios\n{enunciados}",
        formato=HojaRespuestas,
    )
