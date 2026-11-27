"""Modelos de datos: la "forma" de cada cosa que manejan los agentes.

Usamos Pydantic. Cada clase describe los campos y su tipo, y sirve para dos cosas:
1. Pedirle a Claude que responda EXACTAMENTE con esa forma (salidas estructuradas).
2. Guardar y leer los datos como JSON sin errores.

Las clases que rellena Claude no tienen valores por defecto: así le obligamos a
contestar todos los campos (puede contestar null cuando el campo lo permite).
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

# ── Agente Campus ──────────────────────────────────────────────────────────


class Tema(BaseModel):
    numero: int = Field(description="Número del tema, empezando en 1")
    titulo: str
    resumen: str = Field(description="Resumen de 4-6 frases de lo que explica el tema")
    conceptos_clave: list[str] = Field(description="Entre 5 y 12 conceptos, fórmulas o ideas clave")
    pagina_inicio: int | None = Field(description="Página del PDF donde empieza el tema, o null")
    pagina_fin: int | None = Field(description="Página del PDF donde acaba el tema, o null")
    horas_estudio_estimadas: float = Field(description="Horas razonables para estudiarlo bien")


class Temario(BaseModel):
    asignatura: str
    temas: list[Tema]


class Entrega(BaseModel):
    id: str = Field(description="Identificador corto y único, p. ej. 'tarea-2' o 'examen-final'")
    titulo: str
    tipo: Literal["entrega", "examen", "test", "otro"]
    fecha: date = Field(description="Fecha límite (o la recomendada por el profesor) en AAAA-MM-DD")
    peso: str | None = Field(description="Peso en la nota, p. ej. '10 %', o null si no consta")
    temas: list[int] = Field(description="Números de los temas que cubre (vacío si no consta)")
    horas_estimadas: float = Field(description="Horas de trabajo estimadas para prepararla")
    nota: str | None = Field(description="Aclaraciones: otra fecha límite, penalizaciones, etc.")


class Calendario(BaseModel):
    asignatura: str
    profesor: str | None
    evaluacion: str = Field(description="Cómo se evalúa, en una frase (porcentajes, requisitos)")
    entregas: list[Entrega]
    avisos: list[str] = Field(description="Reglas importantes: 'fuera de plazo no se corrige', etc.")


# ── Progreso del estudiante ───────────────────────────────────────────────


class Laguna(BaseModel):
    tema: int
    concepto: str
    que_repasar: str


class Progreso(BaseModel):
    """Lo que has estudiado y lo que te falta reforzar en una asignatura."""

    estudiados: list[int] = []
    lagunas: list[Laguna] = []
    entregadas: list[str] = []  # ids de entregas ya hechas


# ── Agentes Profe y Alumno ────────────────────────────────────────────────


class Ejercicio(BaseModel):
    numero: int
    tipo: Literal["teoria", "problema", "test"]
    enunciado: str
    solucion_referencia: str = Field(description="Solución completa que usará el Profe para corregir")
    criterios: list[str] = Field(description="Qué debe aparecer en una respuesta correcta")


class Examen(BaseModel):
    ejercicios: list[Ejercicio]


class EjercicioParaAlumno(BaseModel):
    """El mismo ejercicio pero SIN la solución: es lo único que ve el Alumno."""

    numero: int
    tipo: str
    enunciado: str


class Respuesta(BaseModel):
    numero: int
    respuesta: str
    confianza: Literal["alta", "media", "baja"]


class HojaRespuestas(BaseModel):
    respuestas: list[Respuesta]


class NotaEjercicio(BaseModel):
    numero: int
    puntuacion: float = Field(description="Nota de 0 a 10")
    comentario: str


class Correccion(BaseModel):
    notas: list[NotaEjercicio]
    lagunas: list[Laguna] = Field(description="Conceptos que conviene repasar (vacío si no hay)")
    resumen: str = Field(description="Valoración global en 2-3 frases, en tono de profe cercano")


# ── Agente Planificador ───────────────────────────────────────────────────


class Bloque(BaseModel):
    """Un trozo del plan: qué hacer, cuándo y cuántas horas."""

    fecha: date
    asignatura: str
    tipo: Literal["estudio", "entrega", "examen", "repaso"]
    descripcion: str
    horas: float
    fecha_limite: date


class Plan(BaseModel):
    generado: date
    bloques: list[Bloque]
    avisos: list[str]


class ExplicacionPlan(BaseModel):
    """Lo que añade Claude al plan calculado: prioridades explicadas en lenguaje humano."""

    resumen: str = Field(description="3-5 frases: qué es lo más importante esta semana y por qué")
    consejos: list[str] = Field(description="2-4 consejos prácticos y concretos")
