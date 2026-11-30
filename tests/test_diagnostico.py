import json

import agente_operaciones.diagnostico as modulo_diagnostico
from agente_operaciones.diagnostico import diagnostico


def test_diagnostico_ok_no_revela_la_clave(config):
    clave = config.groq_api_key.get_secret_value()

    resultado = diagnostico(config)
    serializado = json.dumps(resultado, ensure_ascii=False)

    assert resultado["ok"] is True
    assert resultado["clave_configurada"] is True
    assert resultado["productos"] == 4
    assert resultado["productos_disponibles"] == 3
    assert clave not in serializado
    assert set(resultado) == {
        "ok",
        "modelo",
        "clave_configurada",
        "productos",
        "productos_disponibles",
        "max_intentos",
    }


def test_diagnostico_falla_si_no_hay_productos_disponibles(config, monkeypatch):
    monkeypatch.setattr(modulo_diagnostico, "CATALOGO", {})

    resultado = diagnostico(config)

    assert resultado["ok"] is False
