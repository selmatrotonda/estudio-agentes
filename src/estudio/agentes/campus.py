"""Agente Campus: lee los PDFs de una asignatura y saca calendario y temario.

Hace dos peticiones a Claude:
1. Con las guías y los enunciados → Calendario (entregas, exámenes, fechas, pesos).
2. Con el manual → Temario (temas, resumen, conceptos clave, páginas).

El resultado se guarda en datos/<asignatura>/ y conviene REVISARLO a mano la
primera vez: la IA puede equivocarse con una fecha, y una fecha mal es peor que
no tenerla. Los JSON se pueden editar con cualquier editor de texto.
"""

from datetime import date

from .. import pdfs
from ..almacen import Almacen
from ..config import Rutas
from ..estado import trabajando
from ..llm import ClienteIA
from ..modelos import Calendario, Temario

SISTEMA_CALENDARIO = """Eres el Agente Campus de un sistema que ayuda a una estudiante universitaria
a distancia a organizarse. Lees documentos oficiales de una asignatura (guía docente, guía de la
asignatura, enunciados de actividades) y extraes el calendario de evaluación.

Reglas:
- Incluye solo entregas, actividades, tests y exámenes que aparezcan en el texto. No inventes nada.
- Las fechas van en formato AAAA-MM-DD. El curso es el que se indique en los documentos; si una fecha
  no trae año, dedúcelo del curso académico y de la fecha de hoy que te doy.
- Si hay una fecha recomendada y una fecha límite, usa la recomendada en "fecha" y explica la otra en "nota".
- Si una actividad no tiene fecha en el texto, no la incluyas y menciónalo en "avisos".
- Estima las horas de preparación de forma realista para una estudiante que trabaja (2-15 h por entrega).
- En "avisos" pon reglas que afecten a la planificación: penalizaciones, notas mínimas, fuera de plazo, etc."""

SISTEMA_TEMARIO = """Eres el Agente Campus de un sistema que ayuda a una estudiante universitaria a distancia.
Lees el manual de una asignatura (el texto viene marcado con [Página N]) y extraes su temario.

Reglas:
- Un elemento por tema o unidad del manual, en el orden del manual, numerados desde 1.
- El resumen explica qué se aprende en el tema, en lenguaje claro (4-6 frases).
- Los conceptos clave son los que saldrían en un examen: definiciones, fórmulas, métodos.
- Indica las páginas de inicio y fin de cada tema según las marcas [Página N]; si no puedes, usa null.
- Estima horas de estudio realistas (lectura + comprensión + ejercicios), normalmente 4-12 h por tema."""


def leer_asignatura(asignatura: str, rutas: Rutas, ia: ClienteIA, hoy: date | None = None) -> tuple[Calendario | None, Temario | None]:
    hoy = hoy or date.today()
    almacen = Almacen(rutas.datos)
    cache = almacen.carpeta(asignatura) / "texto"
    docs = pdfs.documentos(rutas.materiales, asignatura)
    if not docs:
        raise FileNotFoundError(f"No hay PDFs en {rutas.materiales / asignatura}")

    def texto_de(tipos: set[str]) -> str:
        partes = []
        for doc in docs:
            if doc.tipo in tipos:
                paginas = pdfs.extraer_paginas(doc.ruta, cache)
                partes.append(f"=== Documento: {doc.nombre} ===\n{pdfs.con_numeros_de_pagina(paginas)}")
        return "\n\n".join(partes)

    calendario = temario = None

    # 1) Calendario: guías + enunciados de actividades (solo para sacar fechas)
    texto_guias = texto_de({"guia", "evaluable"})
    if texto_guias:
        with trabajando(rutas.datos, "campus", "leyendo", f"{asignatura}: guías y actividades"):
            calendario = ia.pedir(
                agente="campus",
                sistema=SISTEMA_CALENDARIO,
                mensaje=f"Hoy es {hoy.isoformat()}. Asignatura: {asignatura}.\n\n{texto_guias}",
                formato=Calendario,
            )
        calendario.asignatura = asignatura  # usamos siempre el nombre de la carpeta
        almacen.guardar_calendario(asignatura, calendario)

    # 2) Temario: el manual (si no hay manual, la guía también lista los temas)
    texto_manual = texto_de({"manual"}) or texto_de({"guia"})
    if texto_manual:
        with trabajando(rutas.datos, "campus", "leyendo", f"{asignatura}: manual"):
            temario = ia.pedir(
                agente="campus",
                sistema=SISTEMA_TEMARIO,
                mensaje=f"Asignatura: {asignatura}.\n\n{texto_manual}",
                formato=Temario,
            )
        temario.asignatura = asignatura
        almacen.guardar_temario(asignatura, temario)

    return calendario, temario


def texto_del_tema(asignatura: str, numero_tema: int, rutas: Rutas) -> str:
    """Las páginas del manual que corresponden a un tema (para el Profe).
    Nunca incluye documentos evaluables."""
    almacen = Almacen(rutas.datos)
    temario = almacen.temario(asignatura)
    tema = next((t for t in temario.temas if t.numero == numero_tema), None) if temario else None
    if tema is None:
        raise ValueError(f"El tema {numero_tema} no existe en el temario de {asignatura}.")
    manuales = [d for d in pdfs.documentos(rutas.materiales, asignatura) if d.tipo == "manual"]
    if not manuales or tema.pagina_inicio is None:
        # Sin páginas, el Profe trabaja con el resumen y los conceptos del temario
        return f"{tema.titulo}\n{tema.resumen}\nConceptos clave: {', '.join(tema.conceptos_clave)}"
    paginas = pdfs.extraer_paginas(manuales[0].ruta, almacen.carpeta(asignatura) / "texto")
    return pdfs.con_numeros_de_pagina(paginas, tema.pagina_inicio, tema.pagina_fin)
