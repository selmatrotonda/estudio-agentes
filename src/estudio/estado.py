"""Estado de los agentes: qué está haciendo cada uno en este momento.

Cada agente avisa aquí cuando empieza y termina una tarea. De momento solo se
guarda en un JSON; en la fase final la oficina en pixel art leerá este fichero
para animar a cada personaje (leyendo, planificando, haciendo ejercicios...).
"""

import json
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Literal

Agente = Literal["campus", "planificador", "alumno", "profe"]
Estado = Literal["descansando", "leyendo", "planificando", "haciendo ejercicios", "corrigiendo", "preparando ejercicios"]


def marcar(datos: Path, agente: Agente, estado: Estado, detalle: str = "") -> None:
    fichero = datos / "estado_agentes.json"
    todos = json.loads(fichero.read_text(encoding="utf-8")) if fichero.exists() else {}
    todos[agente] = {"estado": estado, "detalle": detalle, "desde": datetime.now().isoformat(timespec="seconds")}
    datos.mkdir(parents=True, exist_ok=True)
    fichero.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")


@contextmanager
def trabajando(datos: Path, agente: Agente, estado: Estado, detalle: str = "") -> Iterator[None]:
    """Uso: `with trabajando(datos, "campus", "leyendo", "Tema 1"): ...`
    Marca el estado al empezar y vuelve a "descansando" al acabar (aunque haya error)."""
    marcar(datos, agente, estado, detalle)
    try:
        yield
    finally:
        marcar(datos, agente, "descansando")
