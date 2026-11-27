"""Agente Profe: crea ejercicios de práctica, corrige y detecta lagunas.

Trabaja SOLO con el manual (las páginas del tema), nunca con los enunciados de
las actividades evaluables: los ejercicios son de práctica, no la tarea que se
entrega en la universidad.
"""

from ..llm import ClienteIA
from ..modelos import Correccion, Examen, HojaRespuestas, Laguna, Tema

SISTEMA_CREAR = """Eres el Agente Profe de un sistema de estudio para una estudiante de Ingeniería de
Organización Industrial. Creas ejercicios de PRÁCTICA sobre un tema, a partir del contenido del manual.

Reglas:
- Los ejercicios se basan solo en el contenido del tema que recibes.
- Mezcla tipos: preguntas de teoría, problemas numéricos (si el tema los tiene) y preguntas tipo test.
- Dificultad de examen universitario, de menos a más.
- Si te indico lagunas anteriores, incluye al menos un ejercicio que las trabaje.
- Escribe una solución de referencia completa y los criterios para corregir cada ejercicio.
- Son ejercicios de entrenamiento: no reproduzcas actividades evaluables ni trabajos para entregar."""

SISTEMA_CORREGIR = """Eres el Agente Profe. Corriges las respuestas de una estudiante a ejercicios de práctica.

Reglas:
- Compara cada respuesta con la solución de referencia y los criterios. Puntúa de 0 a 10.
- Comentario breve y útil: qué está bien, qué falta y cómo mejorarlo.
- En "lagunas" pon solo conceptos concretos del temario que conviene repasar (no repitas el mismo
  concepto dos veces). Si todo está bien, deja la lista vacía.
- Sé exigente pero amable, como un buen profesor particular."""


def crear_ejercicios(ia: ClienteIA, asignatura: str, tema: Tema, texto_tema: str, cuantos: int = 5,
                     lagunas_previas: list[Laguna] | None = None) -> Examen:
    lagunas_txt = "\n".join(f"- {l.concepto}: {l.que_repasar}" for l in (lagunas_previas or [])) or "Ninguna."
    return ia.pedir(
        agente="profe",
        sistema=SISTEMA_CREAR,
        mensaje=(f"Asignatura: {asignatura}\nTema {tema.numero}: {tema.titulo}\n"
                 f"Conceptos clave: {', '.join(tema.conceptos_clave)}\n"
                 f"Lagunas anteriores en este tema:\n{lagunas_txt}\n\n"
                 f"Crea {cuantos} ejercicios numerados desde 1.\n\nContenido del tema:\n{texto_tema}"),
        formato=Examen,
    )


def corregir(ia: ClienteIA, tema: Tema, examen: Examen, hoja: HojaRespuestas) -> Correccion:
    respuestas = {r.numero: r.respuesta for r in hoja.respuestas}
    bloques = []
    for e in examen.ejercicios:
        bloques.append(
            f"## Ejercicio {e.numero} ({e.tipo})\nEnunciado: {e.enunciado}\n"
            f"Solución de referencia: {e.solucion_referencia}\nCriterios: {'; '.join(e.criterios)}\n"
            f"Respuesta de la estudiante: {respuestas.get(e.numero, '(sin responder)')}"
        )
    correccion = ia.pedir(
        agente="profe",
        sistema=SISTEMA_CORREGIR,
        mensaje=f"Tema {tema.numero}: {tema.titulo}\n\n" + "\n\n".join(bloques),
        formato=Correccion,
    )
    for laguna in correccion.lagunas:
        laguna.tema = tema.numero  # nos aseguramos de que apunta al tema practicado
    return correccion
