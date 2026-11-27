"""La ÚNICA puerta de salida hacia la API de Claude.

Todos los agentes piden cosas a Claude a través de `ClienteIA.pedir()`. Tenerlo en
un solo sitio permite:
- usar siempre "salidas estructuradas": Claude responde con un objeto Pydantic
  validado (ver modelos.py), nunca con texto libre que haya que interpretar;
- apuntar lo que cuesta cada llamada en datos/gastos.jsonl;
- convertir los errores técnicos en mensajes que se entienden;
- probar los agentes sin gastar dinero, cambiando el cliente por uno falso (tests).
"""

import json
from datetime import datetime
from pathlib import Path
from typing import TypeVar

import anthropic
from pydantic import BaseModel

from . import config

T = TypeVar("T", bound=BaseModel)

# Precio en dólares por millón de tokens: (entrada, salida). Noviembre de 2026.
PRECIOS = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


class ErrorIA(Exception):
    """Un problema al hablar con Claude, explicado en lenguaje normal."""


def coste(modelo: str, tokens_entrada: int, tokens_salida: int) -> float:
    entrada, salida = PRECIOS.get(modelo, PRECIOS["claude-opus-5-5"])
    return (tokens_entrada * entrada + tokens_salida * salida) / 1_000_000


class ClienteIA:
    def __init__(self, modelo: str = config.MODELO, esfuerzo: str = config.ESFUERZO,
                 registro: Path | None = None, cliente=None):
        self.modelo = modelo
        self.esfuerzo = esfuerzo
        self.registro = registro  # fichero donde se apuntan los gastos
        self._cliente = cliente  # se crea al primer uso (así los tests no necesitan clave)

    def _api(self):
        if self._cliente is None:
            try:
                self._cliente = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY del entorno / .env
            except anthropic.AnthropicError as e:
                raise ErrorIA("No encuentro tu clave de API. Copia .env.example como .env y pon tu clave.") from e
        return self._cliente

    def pedir(self, *, agente: str, sistema: str, mensaje: str, formato: type[T], max_tokens: int = 16000) -> T:
        """Manda una petición a Claude y devuelve la respuesta ya convertida en `formato`.

        - `sistema`: el papel del agente (quién es y qué reglas sigue).
        - `mensaje`: los datos concretos de esta petición (texto del PDF, ejercicios...).
        - `formato`: la clase Pydantic con la que debe responder.
        """
        try:
            respuesta = self._api().beta.messages.parse(
                model=self.modelo,
                max_tokens=max_tokens,
                system=sistema,
                messages=[{"role": "user", "content": mensaje}],
                output_format=formato,
                output_config={"effort": self.esfuerzo},
                # Si el modelo rechaza la petición por sus filtros de seguridad,
                # el servidor reintenta solo con un modelo alternativo.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as e:
            raise ErrorIA("La clave de API no es válida. Revisa el fichero .env.") from e
        except anthropic.PermissionDeniedError as e:
            raise ErrorIA("Tu cuenta no tiene permiso para este modelo. Prueba otro en ESTUDIO_MODELO.") from e
        except anthropic.RateLimitError as e:
            raise ErrorIA("Demasiadas peticiones seguidas o sin saldo. Espera un poco o revisa tu crédito en la consola.") from e
        except anthropic.APIConnectionError as e:
            raise ErrorIA("No hay conexión con la API de Claude. ¿Tienes internet?") from e
        except anthropic.APIStatusError as e:
            raise ErrorIA(f"La API de Claude ha devuelto un error {e.status_code}: {e.message}") from e

        self._apuntar_gasto(agente, respuesta)

        if respuesta.stop_reason == "refusal":
            raise ErrorIA("Claude no ha querido responder a esta petición (filtro de seguridad).")
        if respuesta.stop_reason == "max_tokens":
            raise ErrorIA("La respuesta era demasiado larga y se ha cortado. Prueba con menos contenido.")
        if respuesta.parsed_output is None:
            raise ErrorIA("Claude no ha devuelto datos con el formato esperado.")
        return respuesta.parsed_output

    def _apuntar_gasto(self, agente: str, respuesta) -> None:
        if self.registro is None:
            return
        modelo = getattr(respuesta, "model", self.modelo)
        uso = respuesta.usage
        linea = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "agente": agente,
            "modelo": modelo,
            "tokens_entrada": uso.input_tokens,
            "tokens_salida": uso.output_tokens,
            "coste_usd": round(coste(modelo, uso.input_tokens, uso.output_tokens), 4),
        }
        self.registro.parent.mkdir(parents=True, exist_ok=True)
        with self.registro.open("a", encoding="utf-8") as f:
            f.write(json.dumps(linea, ensure_ascii=False) + "\n")


def resumen_gastos(registro: Path) -> dict:
    """Suma lo gastado, en total y por agente."""
    total, por_agente, llamadas = 0.0, {}, 0
    if registro.exists():
        for linea in registro.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                d = json.loads(linea)
                total += d["coste_usd"]
                por_agente[d["agente"]] = por_agente.get(d["agente"], 0) + d["coste_usd"]
                llamadas += 1
    return {"total_usd": round(total, 4), "llamadas": llamadas, "por_agente": {k: round(v, 4) for k, v in por_agente.items()}}
