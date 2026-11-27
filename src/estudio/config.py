"""Configuración general: dónde están las carpetas y qué modelo de IA usar.

Todo se puede cambiar con variables en el fichero .env (ver .env.example),
así no hay que tocar el código.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Carpeta raíz del proyecto (dos niveles por encima de src/estudio/)
RAIZ = Path(__file__).resolve().parents[2]

# Carga las variables del fichero .env (por ejemplo, ANTHROPIC_API_KEY)
load_dotenv(RAIZ / ".env")

MODELO = os.getenv("ESTUDIO_MODELO", "claude-opus-5-5")
# Esfuerzo de razonamiento del modelo: low, medium, high, xhigh o max.
# Más esfuerzo = mejores respuestas pero más tokens (y más coste).
ESFUERZO = os.getenv("ESTUDIO_ESFUERZO", "medium")


@dataclass
class Rutas:
    """Las tres ubicaciones con las que trabaja el programa."""

    materiales: Path  # PDFs del campus (privado, no se sube a GitHub)
    datos: Path  # JSON que generan los agentes (privado)
    disponibilidad: Path  # tus horas de estudio por día

    @classmethod
    def por_defecto(cls) -> "Rutas":
        return cls(
            materiales=Path(os.getenv("ESTUDIO_MATERIALES", RAIZ / "materiales")),
            datos=Path(os.getenv("ESTUDIO_DATOS", RAIZ / "datos")),
            disponibilidad=Path(os.getenv("ESTUDIO_DISPONIBILIDAD", RAIZ / "disponibilidad.toml")),
        )
