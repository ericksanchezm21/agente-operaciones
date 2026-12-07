"""Verifica la Práctica 2C (el asistente de ventas y operaciones). Úsalo desde la raíz de TU proyecto:

    uv run python verificar_semana2c.py

No llama a Groq ni necesita clave. Trabaja en copias temporales; tu proyecto no se toca.
Tarda menos de un minuto.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path.cwd()
MINIMO_PRUEBAS = 160
MINIMO_COMMITS = 34
CLAVE_FALSA = "gsk_verificador_clave_de_prueba_0001"

DRIVER = 'import contextlib\nimport inspect\nimport io\nimport json\nimport logging\nimport sys\nfrom types import SimpleNamespace\n\nimport httpx\nfrom groq import APIConnectionError, InternalServerError, RateLimitError, AuthenticationError, APIStatusError\n\nCLAVE = "gsk_verificador_clave_de_prueba_0001"\nPETICION = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")\nout = {}\n\n\ndef red():\n    return APIConnectionError(request=PETICION)\n\n\ndef _resp(msg):\n    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])\n\n\ndef texto(c):\n    return _resp(SimpleNamespace(content=c, tool_calls=None))\n\n\ndef pide(nombre, args):\n    llamada = SimpleNamespace(id="x1", function=SimpleNamespace(name=nombre, arguments=json.dumps(args)))\n    return _resp(SimpleNamespace(content=None, tool_calls=[llamada]))\n\n\nclass Falso:\n    def __init__(self, *respuestas):\n        self.r = list(respuestas)\n        self.llamadas = 0\n        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._c))\n\n    def _c(self, **kw):\n        self.llamadas += 1\n        if not self.r:\n            raise AssertionError("sin respuestas previstas")\n        x = self.r.pop(0)\n        if isinstance(x, Exception):\n            raise x\n        return x\n\n\ndef marcar(clave, condicion, detalle=""):\n    out[clave] = bool(condicion)\n    if not condicion and detalle:\n        out[clave + "_detalle"] = str(detalle)[:200]\n\n\ndef seguro(clave, funcion):\n    try:\n        funcion()\n    except Exception as e:\n        marcar(clave, False, f"{type(e).__name__}: {e}")\n\n\ntry:\n    from agente_operaciones import agente as mod_agente, herramientas, inventario, registro, reportes\n    from agente_operaciones.agente import (\n        HERRAMIENTAS, MENSAJE_DE_DISCULPA, MENSAJE_TRAS_PEDIDO, Agente, ejecutar,\n    )\n    from agente_operaciones.config import Configuracion\nexcept Exception as e:\n    print("RESULTADO " + json.dumps({"contrato": False, "contrato_detalle": f"No se pudo importar: {type(e).__name__}: {e}"}))\n    sys.exit(0)\n\n\ndef config(**cambios):\n    base = dict(groq_api_key=CLAVE, _env_file=None, pedido_minimo=5)\n    base.update(cambios)\n    return Configuracion(**base)\n\n\ndef limpiar():\n    herramientas.PEDIDOS.clear()\n    herramientas.PROSPECTOS.clear()\n    inventario.reiniciar()\n\n\ndef j(s):\n    return json.loads(s)\n\n\ndef its(*pares):\n    return [{"producto_id": p, "cantidad": c} for p, c in pares]\n\n\ndef registrar(cfg, cliente, *pares):\n    return j(herramientas.registrar_pedido(cfg, cliente, its(*pares)))\n\n\ndef cotizar(cfg, *pares, **extra):\n    return j(herramientas.cotizar_pedido(cfg, its(*pares), **extra))\n\n\ndef stock(pid):\n    return inventario.INVENTARIO.get(pid)\n\n\nclass Registros(logging.Handler):\n    def __init__(self):\n        super().__init__(logging.DEBUG)\n        self.registros = []\n\n    def emit(self, r):\n        self.registros.append(r)\n\n\ndef escenario(cliente, *mensajes, cfg=None, identificador="caos0001"):\n    esperas = []\n    cap = Registros()\n    lg = logging.getLogger("agente")\n    lg.addHandler(cap)\n    nivel = lg.level\n    lg.setLevel(logging.DEBUG)\n    pantalla = io.StringIO()\n    with contextlib.redirect_stdout(pantalla), contextlib.redirect_stderr(pantalla):\n        ag = Agente(cfg or config(), cliente, conversacion_id=identificador, esperar=esperas.append)\n        respuestas = [ag.responder(m) for m in mensajes]\n    lg.removeHandler(cap)\n    lg.setLevel(nivel)\n    fmt = registro.FormatoJson()\n    lineas = [fmt.format(r) for r in cap.registros]\n    return respuestas, ag, cap.registros, pantalla.getvalue() + "\\n".join(lineas)\n\n\nCHICO = (("boligrafos-caja", 2), ("resma-papel", 1))          # 20.0\nP100 = (("boligrafos-caja", 10), ("resma-papel", 5))          # 100.0\nP148 = (("boligrafos-caja", 2), ("resma-papel", 17))          # 148.0\nP150 = (("boligrafos-caja", 10), ("cuaderno-a4", 20))         # 150.0\nP200 = (("boligrafos-caja", 8), ("resma-papel", 19))          # 200.0\nP995 = (("cuaderno-a4", 3), ("boligrafos-caja", 1), ("resma-papel", 10))  # 99.5\n\n\n# --- contrato -----------------------------------------------------------------------------------\ndef contrato():\n    c = Configuracion(groq_api_key="x", _env_file=None)\n    campos = (c.descuento_nivel_1_desde, c.descuento_nivel_1, c.descuento_nivel_2_desde, c.descuento_nivel_2,\n              c.cantidad_prospecto_caliente, c.stock_bajo, c.pedidos_para_cliente_frecuente,\n              c.descuento_cliente_frecuente)\n    nombres = {h["function"]["name"] for h in HERRAMIENTAS}\n    firmas = {\n        "cotizar_pedido": ("config", "items", "cliente"),\n        "registrar_pedido": ("config", "cliente", "items"),\n        "registrar_prospecto": ("config", "nombre", "telefono", "cantidad_estimada", "urgencia", "empresa"),\n        "estado_pedido": ("numero", "cliente"),\n        "cancelar_pedido": ("numero", "cliente"),\n    }\n    firmas_ok = all(\n        list(inspect.signature(getattr(herramientas, f)).parameters) == list(p) for f, p in firmas.items()\n    )\n    inicial = {"cuaderno-a4": 50, "boligrafos-caja": 40, "resma-papel": 30, "organizador-escritorio": 0}\n    ok = (\n        campos == (100, 0.05, 150, 0.10, 20, 10, 2, 0.03)\n        and nombres == {"consultar_producto", "cotizar_pedido", "registrar_pedido", "registrar_prospecto",\n                        "estado_pedido", "cancelar_pedido"}\n        and firmas_ok\n        and inventario.INVENTARIO == inicial\n        and callable(inventario.reiniciar) and callable(inventario.stock_de)\n        and callable(reportes.resumen_del_dia) and callable(reportes.comando_de_operador)\n    )\n    marcar("contrato", ok, f"campos={campos} herramientas={sorted(nombres)} firmas_ok={firmas_ok}")\n\n\ndef conectadas():\n    cfg = config()\n    malas = []\n    for h in HERRAMIENTAS:\n        nombre = h["function"]["name"]\n        r = j(ejecutar(cfg, nombre, {}))\n        if "error" not in r or "no existe" in r["error"]:\n            malas.append(nombre)\n    marcar("conectadas", not malas, f"mal conectadas: {malas}")\n\n\nseguro("contrato", contrato)\nseguro("conectadas", conectadas)\n\n\n# --- ventas -------------------------------------------------------------------------------------\ndef cotizacion_bordes():\n    limpiar()\n    cfg = config()\n    casos = [(P995, 99.5, 0.0, 99.5), (P100, 100.0, 5.0, 95.0), (P148, 148.0, 7.4, 140.6),\n             (P150, 150.0, 15.0, 135.0), (P200, 200.0, 20.0, 180.0), (CHICO, 20.0, 0.0, 20.0)]\n    malos = []\n    for pares, sub, desc, total in casos:\n        r = cotizar(cfg, *pares)\n        if not (r.get("ok") and r.get("subtotal") == sub and r.get("descuento") == desc and r.get("total") == total):\n            malos.append((sub, r.get("subtotal"), r.get("descuento"), r.get("total")))\n    marcar("cotizacion_bordes", not malos and herramientas.PEDIDOS == [], f"casos con diferencia: {malos}")\n\n\ndef cotizado_igual_a_registrado():\n    cfg = config()\n    malos = []\n    for pares in (P100, P148, P150):\n        limpiar()\n        c = cotizar(cfg, *pares)\n        r = registrar(cfg, "Ana", *pares)\n        if c.get("total") != r.get("total") or c.get("descuento") != r.get("descuento"):\n            malos.append((c.get("total"), r.get("total")))\n    marcar("cotizado_igual_registrado", not malos, f"{malos}")\n\n\ndef minimo_maximo():\n    limpiar()\n    cfg = config()\n    ok = (\n        "error" in cotizar(cfg, ("cuaderno-a4", 1))\n        and cotizar(cfg, *P200).get("ok") is True\n        and "error" in cotizar(cfg, *P200, ("cuaderno-a4", 1))\n        and "error" in cotizar(cfg, ("lapiz-hb", 2))\n        and "error" in cotizar(cfg, ("organizador-escritorio", 1))\n        and "error" in cotizar(cfg, ("cuaderno-a4", 21))\n    )\n    marcar("minimo_maximo", ok)\n\n\ndef prospectos():\n    limpiar()\n    cfg = config()\n    casos = [("hoy", 20, "caliente"), ("hoy", 19, "tibio"), ("esta semana", 50, "caliente"),\n             ("este mes", 100, "tibio"), ("explorando", 100, "frio"), ("explorando", 1, "frio")]\n    malos = []\n    for i, (urg, cant, esperado) in enumerate(casos):\n        r = j(herramientas.registrar_prospecto(cfg, f"Cliente{i}", f"809-555-01{i:02d}", cant, urg))\n        if r.get("clasificacion") != esperado:\n            malos.append((urg, cant, r))\n    cfg5 = config(cantidad_prospecto_caliente=5)\n    r5 = j(herramientas.registrar_prospecto(cfg5, "Umbral", "829-555-0199", 5, "hoy"))\n    marcar("prospectos_clasificacion", not malos and r5.get("clasificacion") == "caliente", f"{malos} {r5}")\n\n\ndef prospectos_telefono():\n    limpiar()\n    cfg = config()\n    a = j(herramientas.registrar_prospecto(cfg, "Marta", "809-555-0147", 30, "hoy"))\n    b = j(herramientas.registrar_prospecto(cfg, "Marta", "(809) 555 0147", 5, "este mes", empresa="Quintero SRL"))\n    c = j(herramientas.registrar_prospecto(cfg, "Marta", "+1 809 555 0147", 6, "este mes"))\n    ok = (\n        a.get("actualizado") is False and b.get("actualizado") is True and c.get("actualizado") is True\n        and list(herramientas.PROSPECTOS) == ["8095550147"]\n        and herramientas.PROSPECTOS["8095550147"]["cantidad_estimada"] == 6\n        and b.get("clasificacion") == "tibio"\n    )\n    antes = len(herramientas.PROSPECTOS)\n    malos = [j(herramientas.registrar_prospecto(cfg, "X", t, 5, "hoy")) for t in ("123", "abc", "809555014799")]\n    malos += [j(herramientas.registrar_prospecto(cfg, "X", "809-555-0100", 0, "hoy")),\n              j(herramientas.registrar_prospecto(cfg, "X", "809-555-0100", 5, "mañana")),\n              j(herramientas.registrar_prospecto(cfg, "", "809-555-0100", 5, "hoy"))]\n    ok = ok and all("error" in m for m in malos) and len(herramientas.PROSPECTOS) == antes\n    eco = herramientas.registrar_prospecto(cfg, "Marta", "809-555-0147", 30, "hoy")\n    ok = ok and "Marta" not in eco and "5550147" not in eco\n    marcar("prospectos_telefono", ok, f"{a} {b} {c} {list(herramientas.PROSPECTOS)}")\n\n\nseguro("cotizacion_bordes", cotizacion_bordes)\nseguro("cotizado_igual_registrado", cotizado_igual_a_registrado)\nseguro("minimo_maximo", minimo_maximo)\nseguro("prospectos_clasificacion", prospectos)\nseguro("prospectos_telefono", prospectos_telefono)\n\n\n# --- operaciones --------------------------------------------------------------------------------\ndef stock_basico():\n    limpiar()\n    cfg = config()\n    registrar(cfg, "Ana", ("cuaderno-a4", 3), ("resma-papel", 2))\n    ok = stock("cuaderno-a4") == 47 and stock("resma-papel") == 28\n    inventario.INVENTARIO["resma-papel"] = 3\n    r = registrar(cfg, "Ana", ("resma-papel", 4))\n    ok = ok and "error" in r and stock("resma-papel") == 3 and len(herramientas.PEDIDOS) == 1\n    r = registrar(cfg, "Ana", ("resma-papel", 3))\n    ok = ok and r.get("ok") is True and stock("resma-papel") == 0\n    marcar("stock_basico", ok, f"cuaderno={stock(\'cuaderno-a4\')} resma={stock(\'resma-papel\')}")\n\n\ndef stock_atomico():\n    limpiar()\n    cfg = config()\n    inventario.INVENTARIO["resma-papel"] = 1\n    r = registrar(cfg, "Ana", ("cuaderno-a4", 3), ("resma-papel", 2))\n    ok = "error" in r and stock("cuaderno-a4") == 50 and stock("resma-papel") == 1 and herramientas.PEDIDOS == []\n    limpiar()\n    inventario.INVENTARIO["resma-papel"] = 20\n    r = registrar(cfg, "Ana", ("resma-papel", 12), ("resma-papel", 12))\n    ok = ok and "error" in r and stock("resma-papel") == 20 and herramientas.PEDIDOS == []\n    limpiar()\n    ok = ok and "error" in registrar(cfg, "Ana", ("cuaderno-a4", 1)) and stock("cuaderno-a4") == 50\n    ok = ok and "error" in registrar(cfg, "Ana", ("lapiz-hb", 5)) and "error" in registrar(cfg, "Ana", ("organizador-escritorio", 2))\n    ok = ok and inventario.INVENTARIO == {"cuaderno-a4": 50, "boligrafos-caja": 40, "resma-papel": 30, "organizador-escritorio": 0}\n    marcar("stock_atomico", ok, f"{inventario.INVENTARIO}")\n\n\ndef estado_y_privacidad():\n    limpiar()\n    cfg = config()\n    registrar(cfg, "Ana Pérez", ("cuaderno-a4", 3))\n    propio = j(herramientas.estado_pedido(1, "Ana Pérez"))\n    espacios = j(herramientas.estado_pedido(1, "  ana pérez "))\n    ajeno = herramientas.estado_pedido(1, "Luis")\n    inexistente = herramientas.estado_pedido(99, "Ana Pérez")\n    ok = (\n        propio.get("ok") is True and propio.get("estado") == "registrado" and propio.get("total") == 13.5\n        and espacios.get("ok") is True\n        and "error" in j(ajeno) and ajeno == inexistente\n        and "error" in j(herramientas.estado_pedido(0, "Ana Pérez"))\n    )\n    marcar("estado_privacidad", ok, f"{propio} {ajeno} {inexistente}")\n\n\ndef cancelaciones():\n    limpiar()\n    cfg = config()\n    registrar(cfg, "Ana", ("cuaderno-a4", 3))\n    registrar(cfg, "Luis", ("resma-papel", 2))\n    ajeno = j(herramientas.cancelar_pedido(1, "Luis"))\n    ok = "error" in ajeno and herramientas.PEDIDOS[0]["estado"] == "registrado" and stock("cuaderno-a4") == 47\n    r1 = j(herramientas.cancelar_pedido(1, "Ana"))\n    ok = ok and r1.get("ok") is True and r1.get("estado") == "cancelado" and stock("cuaderno-a4") == 50\n    r2 = j(herramientas.cancelar_pedido(1, "Ana"))\n    ok = ok and r2.get("ok") is True and r2.get("ya_estaba_cancelado") is True and stock("cuaderno-a4") == 50\n    herramientas.PEDIDOS[1]["estado"] = "enviado"\n    r3 = j(herramientas.cancelar_pedido(2, "Luis"))\n    ok = ok and "error" in r3 and herramientas.PEDIDOS[1]["estado"] == "enviado" and stock("resma-papel") == 28\n    ok = ok and "error" in j(herramientas.cancelar_pedido(9, "Ana"))\n    n = registrar(cfg, "Rosa", ("cuaderno-a4", 3)).get("pedido")\n    marcar("cancelaciones", ok and n == 3, f"nuevo pedido numero={n} cuaderno={stock(\'cuaderno-a4\')} {r1} {r2}")\n\n\ndef resumen():\n    limpiar()\n    cfg = config()\n    vacio = reportes.resumen_del_dia(cfg)\n    ok = (\n        vacio.get("pedidos") == {"total": 0, "activos": 0, "cancelados": 0}\n        and vacio.get("ventas") == 0 and vacio.get("ticket_promedio") == 0\n        and vacio.get("stock_bajo") == [{"producto_id": "organizador-escritorio", "stock": 0}]\n        and vacio.get("prospectos") == {"caliente": 0, "tibio": 0, "frio": 0}\n    )\n    registrar(cfg, "Ana Pérez", *P100)\n    registrar(cfg, "Luis Gómez", ("cuaderno-a4", 3))\n    registrar(cfg, "Rosa Díaz", ("cuaderno-a4", 3))\n    herramientas.cancelar_pedido(2, "Luis Gómez")\n    registrar(cfg, "Pedro Sosa", ("resma-papel", 15))\n    herramientas.registrar_prospecto(cfg, "Marta Quintero", "809-555-0147", 30, "hoy")\n    herramientas.registrar_prospecto(cfg, "Carlos Ruiz", "829-555-0100", 5, "este mes")\n    herramientas.registrar_prospecto(cfg, "Elena Paz", "849-555-0199", 5, "explorando")\n    r = reportes.resumen_del_dia(cfg)\n    ids_bajos = sorted(p["producto_id"] for p in r.get("stock_bajo", []))\n    esperado_ventas = round(95.0 + 13.5 + 114.0, 2)\n    ok = (\n        ok\n        and r["pedidos"] == {"total": 4, "activos": 3, "cancelados": 1}\n        and r["ventas"] == esperado_ventas and r["descuentos"] == 11.0\n        and r["ticket_promedio"] == round(esperado_ventas / 3, 2)\n        and ids_bajos == ["organizador-escritorio", "resma-papel"]\n        and r["prospectos"] == {"caliente": 1, "tibio": 1, "frio": 1}\n    )\n    texto_r = json.dumps(r, ensure_ascii=False)\n    privado = [s for s in ("Ana", "Luis", "Rosa", "Pedro", "Marta", "Quintero", "5550147") if s in texto_r]\n    marcar("resumen", ok and not privado, f"{r} privado={privado}")\n\n\nseguro("stock_basico", stock_basico)\nseguro("stock_atomico", stock_atomico)\nseguro("estado_privacidad", estado_y_privacidad)\nseguro("cancelaciones", cancelaciones)\nseguro("resumen", resumen)\n\n\n# --- fallos (lo de la 2B, con el estado nuevo) ---------------------------------------------------\ndef caida_tras_registrar():\n    limpiar()\n    cfg = config()\n    cl = Falso(pide("registrar_pedido", {"cliente": "Ana", "items": its(("cuaderno-a4", 3))}), red(), red(), red())\n    r, ag, _, _ = escenario(cl, "sí, confirmo", cfg=cfg)\n    ok = r[0] == MENSAJE_TRAS_PEDIDO and len(herramientas.PEDIDOS) == 1 and stock("cuaderno-a4") == 47\n    limpiar()\n    cl = Falso(pide("registrar_pedido", {"cliente": "Ana", "items": its(("cuaderno-a4", 3))}), red(), texto("Listo"))\n    r, ag, _, _ = escenario(cl, "sí, confirmo", cfg=cfg)\n    ok = ok and r[0] == "Listo" and len(herramientas.PEDIDOS) == 1 and stock("cuaderno-a4") == 47\n    marcar("caida_tras_registrar", ok, f"pedidos={len(herramientas.PEDIDOS)} stock={stock(\'cuaderno-a4\')}")\n\n\ndef caida_tras_prospecto():\n    limpiar()\n    cfg = config()\n    datos = {"nombre": "Marta", "telefono": "809-555-0147", "cantidad_estimada": 30, "urgencia": "hoy"}\n    cl = Falso(pide("registrar_prospecto", datos), red(), red(), red())\n    r, ag, _, _ = escenario(cl, "quiero 30 cuadernos hoy", cfg=cfg)\n    ok = r[0] == MENSAJE_DE_DISCULPA and [m["role"] for m in ag.historial] == ["system"] and len(herramientas.PROSPECTOS) == 1\n    cl2 = Falso(pide("registrar_prospecto", datos), texto("Anotado"))\n    r2, ag2, _, _ = escenario(cl2, "quiero 30 cuadernos hoy", cfg=cfg, identificador="caos0002")\n    ok = ok and r2[0] == "Anotado" and len(herramientas.PROSPECTOS) == 1\n    marcar("caida_tras_prospecto", ok, f"{r} {len(herramientas.PROSPECTOS)}")\n\n\ndef caida_tras_cancelar():\n    limpiar()\n    cfg = config()\n    reg = pide("registrar_pedido", {"cliente": "Ana", "items": its(("cuaderno-a4", 3))})\n    canc = {"numero": 1, "cliente": "Ana"}\n    cl = Falso(reg, texto("Listo"), pide("cancelar_pedido", canc), red(), red(), red(),\n               pide("cancelar_pedido", canc), texto("Cancelado"))\n    r, ag, _, _ = escenario(cl, "sí", "cancela mi pedido", "cancela mi pedido otra vez", cfg=cfg)\n    ok = (\n        r[1] == MENSAJE_DE_DISCULPA and r[2] == "Cancelado"\n        and herramientas.PEDIDOS[0]["estado"] == "cancelado" and stock("cuaderno-a4") == 50\n    )\n    marcar("caida_tras_cancelar", ok, f"{r} estado={herramientas.PEDIDOS[0][\'estado\']} stock={stock(\'cuaderno-a4\')}")\n\n\nseguro("caida_tras_registrar", caida_tras_registrar)\nseguro("caida_tras_prospecto", caida_tras_prospecto)\nseguro("caida_tras_cancelar", caida_tras_cancelar)\n\n\n# --- rastro y privacidad de lo nuevo --------------------------------------------------------------\ndef rastro_y_privacidad():\n    limpiar()\n    cfg = config()\n    prospecto = {"nombre": "Marta Quintero", "telefono": "809-555-0147", "cantidad_estimada": 30, "urgencia": "hoy"}\n    pedido = {"cliente": "Marta Quintero", "items": its(("cuaderno-a4", 3))}\n    consulta = {"numero": 1, "cliente": "Marta Quintero"}\n    cl = Falso(\n        pide("registrar_prospecto", prospecto), texto("Anotado"),\n        pide("cotizar_pedido", {"items": its(("cuaderno-a4", 3)), "cliente": "Marta Quintero"}), texto("Son 13.50"),\n        pide("registrar_pedido", pedido), texto("Listo"),\n        pide("estado_pedido", consulta), texto("Registrado"),\n        pide("cancelar_pedido", consulta), texto("Cancelado"),\n    )\n    mensajes = ["Soy Marta Quintero, mi teléfono es 809-555-0147, quiero ordenar papel para mi oficina",\n                "¿cuánto cuestan 3 cuadernos?", "sí, confirmo", "¿cómo va mi pedido?", "cancélalo"]\n    r, ag, regs, visible = escenario(cl, *mensajes, cfg=cfg)\n    marcar("rastro", len(regs) >= 20 and all(\n        getattr(x, "conversacion_id", None) == "caos0001" and getattr(x, "mensaje_id", None) in (1, 2, 3, 4, 5) for x in regs),\n        f"{len(regs)} registros")\n    secretos = [CLAVE, "Marta", "Quintero", "809-555-0147", "8095550147", "5550147", "ordenar papel para mi oficina"]\n    filtrados = [s for s in secretos if s in visible]\n    marcar("privacidad", not filtrados, f"aparece: {filtrados}")\n    lineas = "\\n".join(registro.FormatoJson().format(x) for x in regs)\n    formato_ok = all(t in lineas for t in (\'"clasificacion": "caliente"\', \'"pedido": 1\', \'"estado": "cancelado"\'))\n    campos = {}\n    for x in regs:\n        if getattr(x, "herramienta", None):\n            campos[x.herramienta] = x\n    ok = (\n        formato_ok\n        and getattr(campos.get("registrar_prospecto"), "clasificacion", None) == "caliente"\n        and getattr(campos.get("registrar_pedido"), "pedido", None) == 1\n        and getattr(campos.get("cancelar_pedido"), "estado", None) == "cancelado"\n        and all(getattr(campos.get(n), "resultado_ok", None) is True for n in\n                ("registrar_prospecto", "cotizar_pedido", "registrar_pedido", "estado_pedido", "cancelar_pedido"))\n    )\n    marcar("campos_de_registro", ok, f"herramientas registradas: {sorted(campos)}")\n\n\nseguro("rastro", rastro_y_privacidad)\n\n\n# --- el reto: cliente frecuente -----------------------------------------------------------------------\ndef frecuente_basico():\n    limpiar()\n    cfg = config()\n    registrar(cfg, "Ana", *CHICO)\n    segundo = registrar(cfg, "Ana", *CHICO)\n    tercero = registrar(cfg, "Ana", *CHICO)\n    ok = segundo.get("descuento") == 0.0 and tercero.get("descuento") == 0.6 and tercero.get("total") == 19.4\n    grande = registrar(cfg, "Ana", *P100)\n    ok = ok and grande.get("descuento") == 8.0 and grande.get("total") == 92.0\n    cot = cotizar(cfg, *P100, cliente="Ana")\n    sin = cotizar(cfg, *P100)\n    ok = ok and cot.get("total") == 92.0 and sin.get("total") == 95.0\n    marcar("frecuente_basico", ok, f"{segundo} {tercero} {grande} {cot.get(\'total\')} {sin.get(\'total\')}")\n\n\ndef frecuente_reglas():\n    limpiar()\n    cfg = config()\n    registrar(cfg, "Ana", *CHICO)\n    registrar(cfg, "Ana", *CHICO)\n    herramientas.cancelar_pedido(2, "Ana")\n    no_cuenta = registrar(cfg, "Ana", *CHICO)\n    ok = no_cuenta.get("descuento") == 0.0\n    limpiar()\n    registrar(cfg, "Ana", *CHICO)\n    registrar(cfg, " ana ", *CHICO)\n    ok = ok and registrar(cfg, "ANA", *CHICO).get("descuento") == 0.6\n    ok = ok and registrar(cfg, "Luis", *CHICO).get("descuento") == 0.0\n    cfg3 = config(pedidos_para_cliente_frecuente=3, descuento_cliente_frecuente=0.10)\n    limpiar()\n    for _ in range(2):\n        registrar(cfg3, "Rosa", *CHICO)\n    ok = ok and registrar(cfg3, "Rosa", *CHICO).get("descuento") == 0.0\n    ok = ok and registrar(cfg3, "Rosa", *CHICO).get("descuento") == 2.0\n    marcar("frecuente_reglas", ok)\n\n\nseguro("frecuente_basico", frecuente_basico)\nseguro("frecuente_reglas", frecuente_reglas)\nprint("RESULTADO " + json.dumps(out))\n'

HERRAMIENTAS_DEL_README = [
    "consultar_producto", "cotizar_pedido", "registrar_pedido",
    "registrar_prospecto", "estado_pedido", "cancelar_pedido",
]

# Reglas que se cambian desde afuera: si tus pruebas las cuidan, fallan.
REGLAS_CAMBIADAS = {
    "el descuento del primer nivel": {"DESCUENTO_NIVEL_1": "0"},
    "el descuento del segundo nivel": {"DESCUENTO_NIVEL_2": "0"},
    "el descuento de cliente frecuente": {"DESCUENTO_CLIENTE_FRECUENTE": "0"},
    "cuántos pedidos hacen frecuente a un cliente": {"PEDIDOS_PARA_CLIENTE_FRECUENTE": "100"},
    "el umbral del prospecto caliente": {"CANTIDAD_PROSPECTO_CALIENTE": "1000"},
    "el umbral de stock bajo": {"STOCK_BAJO": "0"},
}

resultados = []


def revisar(nombre, condicion, ayuda=""):
    resultados.append((nombre, bool(condicion), ayuda))


def correr(comando, carpeta=None, tiempo=90, extra_env=None, entrada=None):
    entorno = {k: v for k, v in os.environ.items() if k != "GROQ_API_KEY"}
    entorno["PYTHONDONTWRITEBYTECODE"] = "1"
    entorno.update(extra_env or {})
    try:
        return subprocess.run(
            comando, cwd=carpeta or RAIZ, capture_output=True, text=True,
            timeout=tiempo, env=entorno, input=entrada,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(comando, 1, "", "Tiempo agotado")


def leer(ruta):
    p = RAIZ / ruta
    return p.read_text(encoding="utf-8") if p.exists() else ""


def copia_del_proyecto():
    carpeta = Path(tempfile.mkdtemp(prefix="asistente_"))
    destino = carpeta / "p"
    shutil.copytree(RAIZ, destino, ignore=shutil.ignore_patterns(
        ".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".env"))
    if (RAIZ / ".venv").exists():
        os.symlink(RAIZ / ".venv", destino / ".venv")
    return carpeta, destino


# --- 1. Estructura ---------------------------------------------------------------
codigo = ["cotizacion", "inventario", "prospectos", "reportes"]
faltan = [f"agente_operaciones/{m}.py" for m in codigo if not (RAIZ / f"agente_operaciones/{m}.py").exists()]
revisar("Existen cotizacion.py, inventario.py, prospectos.py y reportes.py", not faltan,
        f"Faltan: {', '.join(faltan)}. Fases 2 a 6.")
pruebas = ["test_cotizacion", "test_cotizar_pedido", "test_agente_cotiza", "test_contrato_herramientas",
           "test_prospectos", "test_registrar_prospecto", "test_inventario", "test_pedidos",
           "test_reportes", "test_registro_asistente", "test_cliente_frecuente"]
faltan = [f"tests/{m}.py" for m in pruebas if not (RAIZ / f"tests/{m}.py").exists()]
revisar("Existen los once archivos de pruebas nuevos", not faltan, f"Faltan: {', '.join(faltan)}.")
revisar("Existe simular_jornada.py", (RAIZ / "simular_jornada.py").exists(), "Fase 8.")
skill = leer(".github/skills/agregar-herramienta/SKILL.md")
revisar("La skill agregar-herramienta existe y nombra HERRAMIENTAS y ejecutar",
        "agregar-herramienta" in skill and "HERRAMIENTAS" in skill and "ejecutar" in skill, "Fase 3.")
instr = leer(".github/copilot-instructions.md").lower()
revisar("Las instrucciones incluyen las dos reglas nuevas (estado y datos personales)",
        "dos veces" in instr and "datos personales" in instr, "Fase 8.")
readme = leer("README.md")
faltan = [h for h in HERRAMIENTAS_DEL_README if h not in readme]
revisar("El README presenta el AI Sales & Operations Assistant y lista sus seis herramientas",
        "AI Sales & Operations Assistant" in readme and not faltan,
        f"Falta en el README: {', '.join(faltan) or 'el nombre del proyecto'}. Fase 10.")
decisiones = leer("docs/decisiones.md")
revisar("docs/decisiones.md tiene al menos tres decisiones con su porqué",
        len(re.findall(r"\*\*Por qué", decisiones)) >= 3 and len(decisiones) >= 300, "Fase 10.")
pendientes = leer("docs/pendientes.md")
ok_pend = True
for et in ["Limitaciones de hoy", "Lo que sigue"]:
    hallado = re.search(rf"^#+\s*{et}\s*$(.*?)(?=^#+\s|\Z)", pendientes, re.S | re.M)
    if not hallado or len(hallado.group(1).strip()) < 60:
        ok_pend = False
revisar("docs/pendientes.md responde «Limitaciones de hoy» y «Lo que sigue»", ok_pend,
        "Cada título (## Limitaciones de hoy, ## Lo que sigue) con al menos 60 caracteres. Fase 10.")

# --- 2. La suite ------------------------------------------------------------------
tr = correr(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider"])
revisar("uv run pytest termina en verde, sin clave ni red", tr.returncode == 0, (tr.stdout + tr.stderr)[-300:])
m = re.search(r"(\d+) passed", tr.stdout)
cuantas = int(m.group(1)) if m else 0
revisar(f"Hay al menos {MINIMO_PRUEBAS} pruebas (tienes {cuantas})", cuantas >= MINIMO_PRUEBAS)

# --- 3. Contrato, escenarios y rastro (copia temporal) -------------------------------------
carpeta, destino = copia_del_proyecto()
(destino / "_asistente_driver.py").write_text(DRIVER, encoding="utf-8")
ejecucion = correr(["uv", "run", "python", "_asistente_driver.py"], destino, tiempo=60)
datos = {}
for linea in ejecucion.stdout.splitlines():
    if linea.startswith("RESULTADO "):
        datos = json.loads(linea[len("RESULTADO "):])
shutil.rmtree(carpeta, ignore_errors=True)
if not datos:
    revisar("El asistente se pudo ejecutar contra los escenarios", False, (ejecucion.stdout + ejecucion.stderr)[-300:])
for clave, (nombre, ayuda) in {
    "contrato": ("Contrato: configuración, herramientas, firmas e inventario", "Revisa los nombres de las Fases 2 a 6."),
    "conectadas": ("Las seis herramientas están conectadas en ejecutar", "Fases 2 a 5: el esquema y la línea de ejecutar."),
    "cotizacion_bordes": ("Cotizar: los bordes del descuento por volumen (99.5, 100, 148, 150, 200)", "Fase 2."),
    "cotizado_igual_registrado": ("Lo cotizado es lo que se registra", "Fase 2: registrar_pedido usa la misma cotización."),
    "minimo_maximo": ("Cotizar: mínimo y máximo sobre el subtotal, y los casos inválidos", "Fase 2."),
    "prospectos_clasificacion": ("Prospectos: caliente, tibio y frío, con sus bordes y su umbral", "Fase 3."),
    "prospectos_telefono": ("Prospectos: un teléfono, un prospecto; datos inválidos se rechazan", "Fase 3."),
    "stock_basico": ("Inventario: un pedido descuenta el stock y sin stock no se registra", "Fase 4."),
    "stock_atomico": ("Inventario: si algo falla no se descuenta nada, y el mismo producto se suma", "Fase 4."),
    "estado_privacidad": ("Estado del pedido: solo responde a su dueño y no revela si existe", "Fase 5."),
    "cancelaciones": ("Cancelar: devuelve el stock una sola vez y respeta el estado", "Fase 5."),
    "resumen": ("Resumen del día: cifras correctas y sin datos personales", "Fase 6."),
    "caida_tras_registrar": ("Caída tras registrar: un pedido y el stock descontado una sola vez", "Fases 4 y 5."),
    "caida_tras_prospecto": ("Caída tras registrar un prospecto: repetirlo no lo duplica", "Fase 3."),
    "caida_tras_cancelar": ("Caída tras cancelar: cancelar otra vez no devuelve el stock de nuevo", "Fase 5."),
    "rastro": ("Los registros de las seis herramientas llevan conversacion_id y mensaje_id", "Fase 7."),
    "privacidad": ("Ninguna clave, nombre, teléfono ni mensaje del cliente sale en registros ni en pantalla", "Fase 7."),
    "campos_de_registro": ("Los registros traen clasificacion, pedido y estado", "Fase 7."),
    "frecuente_basico": ("Reto: el cliente frecuente recibe tres puntos más, también al cotizar", "Fase 9."),
    "frecuente_reglas": ("Reto: los cancelados no cuentan, el nombre no distingue mayúsculas y sale de la configuración", "Fase 9."),
}.items():
    r = datos.get(clave)
    revisar(nombre, r is True, f"{ayuda} {'' if r is not None else '(no se pudo comprobar)'} {datos.get(clave + '_detalle', '')}")

# --- 4. Comandos ---------------------------------------------------------------------
resumen = correr(["uv", "run", "python", "main.py"], extra_env={"GROQ_API_KEY": CLAVE_FALSA}, entrada="/resumen\nsalir\n")
revisar("main.py atiende /resumen sin llamar al modelo",
        resumen.returncode == 0 and '"ventas"' in resumen.stdout and '"stock_bajo"' in resumen.stdout,
        (resumen.stdout + resumen.stderr)[-250:] + " Fase 6.")
salud = correr(["uv", "run", "python", "main.py", "--salud"], extra_env={"GROQ_API_KEY": CLAVE_FALSA})
try:
    info = json.loads(salud.stdout[salud.stdout.index("{"):])
except ValueError:
    info = {}
revisar("main.py --salud sigue respondiendo ok y sin revelar la clave",
        info.get("ok") is True and CLAVE_FALSA not in salud.stdout, (salud.stdout + salud.stderr)[-250:])
jornada = correr(["uv", "run", "python", "simular_jornada.py"])
revisar("simular_jornada.py muestra la jornada completa y su resumen",
        jornada.returncode == 0 and "RESUMEN DEL DÍA" in jornada.stdout and "respuesta_degradada" in jornada.stdout
        and '"ventas": 13.5' in jornada.stdout, (jornada.stdout + jornada.stderr)[-250:] + " Fase 8.")

# --- 5. ¿Tus pruebas cuidan las reglas? ---------------------------------------------------------
detectadas, sin_detectar = [], []
for regla, extra in REGLAS_CAMBIADAS.items():
    r = correr(["uv", "run", "pytest", "-q", "-x", "-p", "no:cacheprovider"], extra_env=extra)
    (detectadas if r.returncode != 0 and "Tiempo agotado" not in r.stderr else sin_detectar).append(regla)
revisar(f"Tus pruebas detectan cuando una regla cambia ({len(detectadas)} de {len(REGLAS_CAMBIADAS)})",
        len(detectadas) >= len(REGLAS_CAMBIADAS) - 1,
        "Ninguna prueba falló al cambiar: " + "; ".join(sin_detectar) + ". Escribe una prueba que dependa de esa regla.")

# --- 6. Git ----------------------------------------------------------------------------------
rama = correr(["git", "branch", "--show-current"]).stdout.strip()
revisar("Estás en la rama semana2-asistente", rama == "semana2-asistente", f"Rama actual: {rama}")
commits = correr(["git", "rev-list", "--count", "HEAD"]).stdout.strip()
revisar(f"Al menos {MINIMO_COMMITS} commits en la historia", commits.isdigit() and int(commits) >= MINIMO_COMMITS,
        f"Tienes {commits}.")
sucio = correr(["git", "status", "--porcelain"]).stdout.strip()
revisar("No hay cambios sin guardar", sucio == "", "Haz commit de lo pendiente.")
claves = correr(["git", "grep", "-lE", "gsk_[A-Za-z0-9]{20,}", "HEAD"]).stdout.strip()
revisar("Ninguna clave gsk_ en Git", claves == "")

# --- Resumen ---------------------------------------------------------------------------------
print()
fallos = 0
for nombre, ok, ayuda in resultados:
    print(("✅ " if ok else "❌ ") + nombre)
    if not ok:
        fallos += 1
        if ayuda:
            print("     ->", str(ayuda).strip().replace("\n", " ")[:300])
print(f"\n{len(resultados) - fallos}/{len(resultados)} comprobaciones en verde.")
sys.exit(1 if fallos else 0)
