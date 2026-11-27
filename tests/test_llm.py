"""Pruebas de la puerta hacia la API, con un cliente falso (sin red y sin gastar)."""

from types import SimpleNamespace

import pytest

from estudio.llm import ClienteIA, ErrorIA, coste, resumen_gastos
from estudio.modelos import ExplicacionPlan

RESPUESTA_OK = ExplicacionPlan(resumen="Todo bien.", consejos=["Descansa."])


def cliente_falso(stop_reason="end_turn", parsed=RESPUESTA_OK, guardar=None):
    def parse(**kwargs):
        if guardar is not None:
            guardar.update(kwargs)
        return SimpleNamespace(stop_reason=stop_reason, parsed_output=parsed, model="claude-opus-5-5",
                               usage=SimpleNamespace(input_tokens=1000, output_tokens=500))
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))


def test_coste_por_modelo():
    assert coste("claude-opus-5-5", 1_000_000, 0) == 4.0
    assert coste("claude-sonnet-5-5", 0, 1_000_000) == 10.0


def test_pide_con_formato_y_apunta_el_gasto(tmp_path):
    enviado = {}
    registro = tmp_path / "gastos.jsonl"
    ia = ClienteIA(registro=registro, cliente=cliente_falso(guardar=enviado))
    respuesta = ia.pedir(agente="planificador", sistema="s", mensaje="m", formato=ExplicacionPlan)
    assert respuesta == RESPUESTA_OK
    assert enviado["output_format"] is ExplicacionPlan
    assert enviado["model"] == "claude-opus-5-5"
    r = resumen_gastos(registro)
    assert r["llamadas"] == 1
    assert r["total_usd"] == pytest.approx(coste("claude-opus-5-5", 1000, 500), abs=1e-4)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_errores_se_explican(stop_reason):
    ia = ClienteIA(cliente=cliente_falso(stop_reason=stop_reason))
    with pytest.raises(ErrorIA):
        ia.pedir(agente="x", sistema="s", mensaje="m", formato=ExplicacionPlan)


def test_sin_datos_validos_es_un_error():
    ia = ClienteIA(cliente=cliente_falso(parsed=None))
    with pytest.raises(ErrorIA):
        ia.pedir(agente="x", sistema="s", mensaje="m", formato=ExplicacionPlan)
