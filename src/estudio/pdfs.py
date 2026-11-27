"""Lectura de PDFs: encuentra los documentos de cada asignatura y saca su texto.

El texto se extrae EN TU ORDENADOR con la librería pypdf (gratis) y solo después se
manda a Claude. Mandar texto en vez del PDF entero gasta muchos menos tokens.

Cada documento se clasifica según la subcarpeta en la que lo guardes:

    materiales/<Asignatura>/guias/       → guía docente, guía de la asignatura
    materiales/<Asignatura>/manual/      → el manual o temario
    materiales/<Asignatura>/evaluables/  → enunciados de tareas, actividades y exámenes
    materiales/<Asignatura>/otros/       → presentaciones, apuntes de clase...

IMPORTANTE (uso ético): los documentos "evaluables" solo los lee el Agente Campus
para sacar fechas. Los agentes Alumno y Profe NUNCA los reciben.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pypdf import PdfReader

TipoDoc = Literal["guia", "manual", "evaluable", "otro"]

# Si un PDF no está en una subcarpeta conocida, se adivina por palabras del nombre.
# El orden importa: primero se mira si es evaluable, para ir siempre a lo seguro.
_PALABRAS = [
    ("evaluable", ("evaluable", "actividad", "tarea", "asignaci", "enunciado", "examen", "portafolio", "portfolio", "evaluaci")),
    ("guia", ("guia", "guía")),
    ("manual", ("manual", "temario")),
]

TOKENS_POR_CARACTER = 1 / 3.5  # aproximación para texto en español


@dataclass
class Documento:
    ruta: Path
    asignatura: str
    tipo: TipoDoc

    @property
    def nombre(self) -> str:
        return self.ruta.name


def clasificar(ruta_relativa: Path) -> TipoDoc:
    """Decide el tipo de documento a partir de su carpeta y su nombre."""
    partes = [p.lower() for p in ruta_relativa.parts]
    carpeta = partes[0] if len(partes) > 1 else ""
    por_carpeta = {"guias": "guia", "guía": "guia", "guia": "guia", "manual": "manual",
                   "evaluables": "evaluable", "otros": "otro"}
    if carpeta in por_carpeta:
        return por_carpeta[carpeta]  # type: ignore[return-value]
    texto = " ".join(partes)
    for tipo, palabras in _PALABRAS:
        if any(p in texto for p in palabras):
            return tipo  # type: ignore[return-value]
    return "otro"


def asignaturas(materiales: Path) -> list[str]:
    """Cada subcarpeta de materiales/ es una asignatura."""
    if not materiales.exists():
        return []
    return sorted(p.name for p in materiales.iterdir() if p.is_dir())


def documentos(materiales: Path, asignatura: str) -> list[Documento]:
    base = materiales / asignatura
    return [
        Documento(ruta=pdf, asignatura=asignatura, tipo=clasificar(pdf.relative_to(base)))
        for pdf in sorted(base.rglob("*"))
        if pdf.is_file() and pdf.suffix.lower() == ".pdf"
    ]


def extraer_paginas(pdf: Path, cache: Path | None = None) -> list[str]:
    """Devuelve el texto de cada página. Si hay caché, no vuelve a leer el PDF."""
    if cache is not None:
        fichero_cache = cache / (pdf.stem + ".json")
        if fichero_cache.exists() and fichero_cache.stat().st_mtime >= pdf.stat().st_mtime:
            return json.loads(fichero_cache.read_text(encoding="utf-8"))
    paginas = [(pagina.extract_text() or "").strip() for pagina in PdfReader(pdf).pages]
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
        fichero_cache.write_text(json.dumps(paginas, ensure_ascii=False), encoding="utf-8")
    return paginas


def con_numeros_de_pagina(paginas: list[str], desde: int = 1, hasta: int | None = None) -> str:
    """Une las páginas marcando dónde empieza cada una: así Claude puede citar páginas."""
    hasta = hasta or len(paginas)
    trozos = [f"[Página {n}]\n{paginas[n - 1]}" for n in range(max(desde, 1), min(hasta, len(paginas)) + 1)]
    return "\n\n".join(trozos)


def estimar_tokens(texto: str) -> int:
    return int(len(texto) * TOKENS_POR_CARACTER)
