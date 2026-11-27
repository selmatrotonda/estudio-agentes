"""Almacén: dónde y cómo se guardan los datos que generan los agentes.

Los agentes no hablan entre ellos directamente: se dejan "notas" en ficheros JSON
dentro de la carpeta datos/. Así cada paso se puede revisar (¡y corregir a mano!)
antes de seguir. Estructura:

    datos/
    ├── estado_agentes.json          ← qué hace cada agente ahora (para la oficina visual)
    ├── gastos.jsonl                 ← cada llamada a la API y lo que ha costado
    └── sistemas-de-produccion/
        ├── calendario.json          ← entregas y fechas (Agente Campus)
        ├── temario.json             ← temas y conceptos (Agente Campus)
        ├── progreso.json            ← temas estudiados y lagunas
        ├── texto/                   ← texto extraído de los PDFs (caché)
        └── practicas/               ← sesiones de práctica (Alumno + Profe)
"""

import json
import re
import unicodedata
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from .modelos import Calendario, Progreso, Temario

M = TypeVar("M", bound=BaseModel)


def slug(texto: str) -> str:
    """'Sistemas de Producción' -> 'sistemas-de-produccion' (nombre seguro para carpetas)."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")


def guardar(modelo: BaseModel, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(modelo.model_dump_json(indent=2), encoding="utf-8")


def cargar(clase: type[M], ruta: Path) -> M | None:
    if not ruta.exists():
        return None
    return clase.model_validate_json(ruta.read_text(encoding="utf-8"))


class Almacen:
    def __init__(self, datos: Path):
        self.datos = datos

    def carpeta(self, asignatura: str) -> Path:
        return self.datos / slug(asignatura)

    # ── Lectura/escritura de cada tipo de dato ──

    def calendario(self, asignatura: str) -> Calendario | None:
        return cargar(Calendario, self.carpeta(asignatura) / "calendario.json")

    def temario(self, asignatura: str) -> Temario | None:
        return cargar(Temario, self.carpeta(asignatura) / "temario.json")

    def progreso(self, asignatura: str) -> Progreso:
        return cargar(Progreso, self.carpeta(asignatura) / "progreso.json") or Progreso()

    def guardar_calendario(self, asignatura: str, cal: Calendario) -> None:
        guardar(cal, self.carpeta(asignatura) / "calendario.json")

    def guardar_temario(self, asignatura: str, temario: Temario) -> None:
        guardar(temario, self.carpeta(asignatura) / "temario.json")

    def guardar_progreso(self, asignatura: str, progreso: Progreso) -> None:
        guardar(progreso, self.carpeta(asignatura) / "progreso.json")

    def asignaturas_con_datos(self) -> list[str]:
        """Asignaturas que ya ha leído el Agente Campus (tienen calendario o temario)."""
        if not self.datos.exists():
            return []
        nombres = []
        for carpeta in sorted(p for p in self.datos.iterdir() if p.is_dir()):
            for fichero in ("calendario.json", "temario.json"):
                ruta = carpeta / fichero
                if ruta.exists():
                    nombres.append(json.loads(ruta.read_text(encoding="utf-8"))["asignatura"])
                    break
        return nombres


def buscar_asignatura(texto: str, disponibles: list[str]) -> str:
    """Permite escribir solo un trozo del nombre: 'sistemas' -> 'Sistemas de Produccion'."""
    buscado = slug(texto)
    coincidencias = [a for a in disponibles if buscado in slug(a)]
    if len(coincidencias) == 1:
        return coincidencias[0]
    exactas = [a for a in coincidencias if slug(a) == buscado]
    if len(exactas) == 1:
        return exactas[0]
    if not coincidencias:
        raise ValueError(f"No encuentro ninguna asignatura que contenga «{texto}». Hay: {', '.join(disponibles) or 'ninguna'}")
    raise ValueError(f"«{texto}» coincide con varias asignaturas: {', '.join(coincidencias)}. Sé más concreta.")
