import pytest

from agente_operaciones.catalogo import CATALOGO
from agente_operaciones.config import Configuracion
from agente_operaciones.cotizacion import ErrorDeNegocio, calcular_cotizacion
from agente_operaciones.modelos import ItemPedido


def _items(*productos: tuple[str, int]) -> list[ItemPedido]:
    return [
        ItemPedido(producto_id=producto_id, cantidad=cantidad)
        for producto_id, cantidad in productos
    ]


def test_pedido_pequeno_no_lleva_descuento(config):
    items = _items(("cuaderno-a4", 2))

    cotizacion = calcular_cotizacion(config, items)

    assert cotizacion["subtotal"] == pytest.approx(9.0)
    assert cotizacion["descuento_pct"] == 0
    assert cotizacion["descuento"] == pytest.approx(0.0)
    assert cotizacion["total"] == pytest.approx(9.0)


@pytest.mark.parametrize(
    ("productos", "subtotal", "descuento_pct", "descuento", "total"),
    [
        (
            (("cuaderno-a4", 3), ("boligrafos-caja", 1), ("resma-papel", 10)),
            99.5,
            0,
            0.0,
            99.5,
        ),
        (
            (("boligrafos-caja", 10), ("resma-papel", 5)),
            100.0,
            0.05,
            5.0,
            95.0,
        ),
        (
            (("boligrafos-caja", 2), ("resma-papel", 17)),
            148.0,
            0.05,
            7.4,
            140.6,
        ),
        (
            (("boligrafos-caja", 10), ("cuaderno-a4", 20)),
            150.0,
            0.10,
            15.0,
            135.0,
        ),
        (
            (("boligrafos-caja", 8), ("resma-papel", 19)),
            200.0,
            0.10,
            20.0,
            180.0,
        ),
    ],
)
def test_descuentos_aplican_en_los_limites_del_subtotal(
    config, productos, subtotal, descuento_pct, descuento, total
):
    items = _items(*productos)

    cotizacion = calcular_cotizacion(config, items)

    assert cotizacion["subtotal"] == pytest.approx(subtotal)
    assert cotizacion["descuento_pct"] == pytest.approx(descuento_pct)
    assert cotizacion["descuento"] == pytest.approx(descuento)
    assert cotizacion["total"] == pytest.approx(total)


def test_lineas_detallan_producto_cantidad_precio_e_importe(config):
    items = _items(("cuaderno-a4", 2), ("resma-papel", 1))

    cotizacion = calcular_cotizacion(config, items)

    assert cotizacion["lineas"] == [
        {
            "producto_id": "cuaderno-a4",
            "nombre": "Cuaderno A4",
            "cantidad": 2,
            "precio": 4.5,
            "importe": 9.0,
        },
        {
            "producto_id": "resma-papel",
            "nombre": "Resma de papel",
            "cantidad": 1,
            "precio": 8.0,
            "importe": 8.0,
        },
    ]


def test_pedido_minimo_se_comprueba_con_el_subtotal(config):
    items = _items(("cuaderno-a4", 1))

    with pytest.raises(ErrorDeNegocio, match="mínimo"):
        calcular_cotizacion(config, items)


def test_monto_maximo_se_comprueba_antes_del_descuento(config):
    en_el_maximo = _items(("boligrafos-caja", 8), ("resma-papel", 19))
    sobre_el_maximo = en_el_maximo + _items(("cuaderno-a4", 1))

    cotizacion = calcular_cotizacion(config, en_el_maximo)

    assert cotizacion["subtotal"] == pytest.approx(200.0)
    assert cotizacion["total"] == pytest.approx(180.0)
    with pytest.raises(ErrorDeNegocio, match="máximo"):
        calcular_cotizacion(config, sobre_el_maximo)


@pytest.mark.parametrize(
    ("productos", "habilitar_organizador"),
    [
        ((("lapiz-hb", 1),), False),
        ((("organizador-escritorio", 1),), False),
        ((("cuaderno-a4", 21),), False),
        (
            (
                ("cuaderno-a4", 1),
                ("boligrafos-caja", 1),
                ("resma-papel", 1),
                ("organizador-escritorio", 1),
            ),
            True,
        ),
    ],
)
def test_rechaza_productos_o_cantidades_invalidos(
    config, productos, habilitar_organizador, monkeypatch
):
    if habilitar_organizador:
        monkeypatch.setattr(CATALOGO["organizador-escritorio"], "disponible", True)
    items = _items(*productos)

    with pytest.raises(ErrorDeNegocio):
        calcular_cotizacion(config, items)


def test_niveles_de_descuento_se_obtienen_de_configuracion():
    config = Configuracion(
        groq_api_key="prueba",
        _env_file=None,
        pedido_minimo=5,
        descuento_nivel_1_desde=20,
        descuento_nivel_1=0.10,
    )
    items = _items(("resma-papel", 3))

    cotizacion = calcular_cotizacion(config, items)

    assert cotizacion["subtotal"] == pytest.approx(24.0)
    assert cotizacion["descuento_pct"] == pytest.approx(0.10)
    assert cotizacion["descuento"] == pytest.approx(2.4)
