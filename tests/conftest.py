"""Piezas compartidas por las pruebas: datos de ejemplo y una IA falsa que no gasta dinero."""

import shutil
from datetime import date
from pathlib import Path

import pytest

from estudio.config import Rutas
from estudio.llm import ClienteIA
from estudio.modelos import Calendario, Entrega, Tema, Temario

RAIZ = Path(__file__).resolve().parents[1]


def tema(n: int, horas: float = 4) -> Tema:
    return Tema(numero=n, titulo=f"Tema {n}", resumen=f"Resumen del tema {n}.", conceptos_clave=[f"concepto {n}"],
                pagina_inicio=None, pagina_fin=None, horas_estudio_estimadas=horas)


def entrega(id: str, fecha: date, temas: list[int], horas: float = 3, tipo: str = "entrega") -> Entrega:
    return Entrega(id=id, titulo=id, tipo=tipo, fecha=fecha, peso=None, temas=temas, horas_estimadas=horas, nota=None)


def calendario(asig: str, entregas: list[Entrega]) -> Calendario:
    return Calendario(asignatura=asig, profesor=None, evaluacion="", entregas=entregas, avisos=[])


def temario(asig: str, temas: list[Tema]) -> Temario:
    return Temario(asignatura=asig, temas=temas)


class IAFalsa(ClienteIA):
    """Sustituye a Claude: devuelve respuestas preparadas y apunta lo que se le pidió."""

    def __init__(self, respuestas: dict):
        super().__init__(registro=None, cliente=object())
        self.respuestas = respuestas  # clase de formato -> objeto a devolver
        self.llamadas: list[dict] = []

    def pedir(self, *, agente, sistema, mensaje, formato, max_tokens=16000):
        self.llamadas.append({"agente": agente, "sistema": sistema, "mensaje": mensaje, "formato": formato})
        return self.respuestas[formato].model_copy(deep=True)


@pytest.fixture
def rutas(tmp_path) -> Rutas:
    return Rutas(materiales=tmp_path / "materiales", datos=tmp_path / "datos",
                 disponibilidad=RAIZ / "disponibilidad.toml")


@pytest.fixture
def rutas_ejemplo(tmp_path) -> Rutas:
    """Copia de los datos de ejemplo, para poder modificarlos sin tocar el repositorio."""
    shutil.copytree(RAIZ / "ejemplo" / "datos", tmp_path / "datos",  # sin los ficheros que genera la demo
                    ignore=shutil.ignore_patterns("plan.*", "estado_agentes.json", "gastos.jsonl", "texto", "practicas"))
    return Rutas(materiales=tmp_path / "materiales", datos=tmp_path / "datos",
                 disponibilidad=RAIZ / "disponibilidad.toml")
