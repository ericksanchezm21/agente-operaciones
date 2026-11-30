"""Verifica la Práctica 2B (Fallar bien). Úsalo desde la raíz de TU proyecto:

    uv run python verificar_semana2b.py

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
MINIMO_PRUEBAS = 55
CLAVE_FALSA = "gsk_verificador_clave_de_prueba_0001"

AGENTE_SIN_ARREGLO = 'import json\nimport logging\nimport time\nimport uuid\nfrom groq import Groq\nfrom agente_operaciones.config import Configuracion\nfrom agente_operaciones.errores import ErrorDelModelo\nfrom agente_operaciones.herramientas import consultar_producto, registrar_pedido\nfrom agente_operaciones.modelo import llamar_modelo\n\nlogger = logging.getLogger("agente.conversacion")\n\nMENSAJE_DE_DISCULPA = (\n    "Disculpa, tengo un problema técnico en este momento. "\n    "Intenta de nuevo en unos minutos."\n)\nMENSAJE_TRAS_PEDIDO = (\n    "Tu pedido quedó registrado, pero no pude enviarte la confirmación completa. "\n    "Escríbenos en unos minutos para verificarlo."\n)\n\nSYSTEM_PROMPT = (\n    "Eres el asistente de Suministros Norte, una tienda en línea de papelería y oficina. "\n    "Responde en español, breve y amable. "\n    "Usa las herramientas para precios y pedidos; no inventes datos. "\n    "Antes de registrar un pedido, confirma con el cliente y espera su sí."\n)\nHERRAMIENTAS = [\n    {\n        "type": "function",\n        "function": {\n            "name": "consultar_producto",\n            "description": (\n                "Busca un producto por nombre y devuelve su precio y si está disponible. "\n                "Úsala cuando pregunten por un producto o un precio."\n            ),\n            "parameters": {\n                "type": "object",\n                "properties": {\n                    "nombre": {"type": "string", "description": "Nombre del producto"}\n                },\n                "required": ["nombre"],\n            },\n        },\n    },\n    {\n        "type": "function",\n        "function": {\n            "name": "registrar_pedido",\n            "description": (\n                "Registra un pedido confirmado por el cliente. "\n                "Úsala solo después de que el cliente diga que sí."\n            ),\n            "parameters": {\n                "type": "object",\n                "properties": {\n                    "cliente": {"type": "string", "description": "Nombre del cliente"},\n                    "items": {\n                        "type": "array",\n                        "description": "Productos del pedido, con la cantidad de cada uno",\n                        "items": {\n                            "type": "object",\n                            "properties": {\n                                "producto_id": {\n                                    "type": "string",\n                                    "description": "Id del producto, tal como lo devuelve consultar_producto",\n                                },\n                                "cantidad": {\n                                    "type": "integer",\n                                    "description": "Cuántas unidades (1 o más)",\n                                },\n                            },\n                            "required": ["producto_id", "cantidad"],\n                        },\n                    },\n                },\n                "required": ["cliente", "items"],\n            },\n        },\n    },\n]\n\n\ndef ejecutar(config: Configuracion, nombre: str, argumentos: dict) -> str:\n    try:\n        if nombre == "consultar_producto":\n            return consultar_producto(**argumentos)\n        if nombre == "registrar_pedido":\n            return registrar_pedido(config, **argumentos)\n        return json.dumps(\n            {"error": f"La herramienta \'{nombre}\' no existe."}, ensure_ascii=False\n        )\n    except TypeError as e:\n        return json.dumps({"error": f"Argumentos incorrectos: {e}"}, ensure_ascii=False)\n\n\nclass Agente:\n    def __init__(\n        self,\n        config: Configuracion,\n        cliente: Groq | None = None,\n        conversacion_id: str | None = None,\n        esperar=time.sleep,\n    ):\n        self.config = config\n        self.cliente = cliente or Groq(\n            api_key=config.groq_api_key.get_secret_value(),\n            timeout=config.timeout_segundos,\n            max_retries=0,\n        )\n        self.conversacion_id = conversacion_id or uuid.uuid4().hex[:8]\n        self.esperar = esperar\n        self.mensajes_recibidos = 0\n        self.historial = [{"role": "system", "content": SYSTEM_PROMPT}]\n\n    def _llamar(self, contexto: dict, **solicitud):\n        return llamar_modelo(\n            self.cliente,\n            self.config,\n            contexto=contexto,\n            esperar=self.esperar,\n            model=self.config.modelo,\n            messages=self.historial,\n            **solicitud,\n        )\n\n    def responder(self, mensaje: str) -> str:\n        self.mensajes_recibidos += 1\n        contexto = {\n            "conversacion_id": self.conversacion_id,\n            "mensaje_id": self.mensajes_recibidos,\n        }\n        logger.info("mensaje_recibido", extra=contexto)\n        largo_inicial = len(self.historial)\n        self.historial.append({"role": "user", "content": mensaje})\n        pedido_registrado = False\n        try:\n            respuesta = self._llamar(contexto, tools=HERRAMIENTAS)\n            msg = respuesta.choices[0].message\n            if msg.tool_calls:\n                self.historial.append(\n                    {\n                        "role": "assistant",\n                        "content": msg.content or "",\n                        "tool_calls": [\n                            {\n                                "id": c.id,\n                                "type": "function",\n                                "function": {\n                                    "name": c.function.name,\n                                    "arguments": c.function.arguments,\n                                },\n                            }\n                            for c in msg.tool_calls\n                        ],\n                    }\n                )\n                for c in msg.tool_calls:\n                    try:\n                        argumentos = json.loads(c.function.arguments)\n                    except json.JSONDecodeError:\n                        resultado = json.dumps(\n                            {"error": "Argumentos ilegibles."}, ensure_ascii=False\n                        )\n                    else:\n                        resultado = ejecutar(self.config, c.function.name, argumentos)\n                    ok = "error" not in json.loads(resultado)\n                    pedido_registrado = pedido_registrado or (\n                        ok and c.function.name == "registrar_pedido"\n                    )\n                    logger.info(\n                        "herramienta_ejecutada",\n                        extra={\n                            **contexto,\n                            "herramienta": c.function.name,\n                            "resultado_ok": ok,\n                        },\n                    )\n                    self.historial.append(\n                        {\n                            "role": "tool",\n                            "tool_call_id": c.id,\n                            "name": c.function.name,\n                            "content": resultado,\n                        }\n                    )\n                respuesta = self._llamar(contexto)\n                msg = respuesta.choices[0].message\n        except ErrorDelModelo as e:\n            logger.error(\n                "respuesta_degradada",\n                extra={**contexto, "error": type(e).__name__},\n            )\n            if not pedido_registrado:\n                del self.historial[largo_inicial:]\n                return MENSAJE_DE_DISCULPA\n            mensaje = MENSAJE_TRAS_PEDIDO\n            self.historial.append({"role": "assistant", "content": mensaje})\n            return mensaje\n        texto = msg.content or ""\n        self.historial.append({"role": "assistant", "content": texto})\n        return texto\n'

DRIVER = 'import contextlib\nimport inspect\nimport io\nimport json\nimport logging\nimport sys\nfrom types import SimpleNamespace\n\nimport httpx\nfrom groq import (\n    APIConnectionError, APIStatusError, AuthenticationError, InternalServerError,\n    RateLimitError,\n)\n\nCLAVE = "gsk_verificador_clave_de_prueba_0001"\nSECRETOS = [CLAVE, "Marta", "Quintero", "809-555-0147", "ordenar papel para mi oficina"]\nPETICION = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")\nout = {}\n\n\ndef fallo_http(codigo, retry_after=None):\n    cab = {"retry-after": str(retry_after)} if retry_after is not None else {}\n    resp = httpx.Response(codigo, headers=cab, request=PETICION)\n    clase = {401: AuthenticationError, 429: RateLimitError}.get(\n        codigo, InternalServerError if codigo >= 500 else APIStatusError)\n    return clase("fallo simulado", response=resp, body=None)\n\n\ndef red():\n    return APIConnectionError(request=PETICION)\n\n\ndef _resp(msg):\n    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])\n\n\ndef texto(c):\n    return _resp(SimpleNamespace(content=c, tool_calls=None))\n\n\ndef pide(nombre, args):\n    llamada = SimpleNamespace(id="x1", function=SimpleNamespace(name=nombre, arguments=json.dumps(args)))\n    return _resp(SimpleNamespace(content=None, tool_calls=[llamada]))\n\n\nclass Falso:\n    def __init__(self, *respuestas):\n        self.r = list(respuestas)\n        self.llamadas = 0\n        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._c))\n\n    def _c(self, **kw):\n        self.llamadas += 1\n        if not self.r:\n            raise AssertionError("sin respuestas previstas")\n        x = self.r.pop(0)\n        if isinstance(x, Exception):\n            raise x\n        return x\n\n\ndef marcar(clave, condicion, detalle=""):\n    out[clave] = bool(condicion)\n    if not condicion and detalle:\n        out[clave + "_detalle"] = str(detalle)[:160]\n\n\ntry:\n    from agente_operaciones import agente as mod_agente, herramientas, registro, modelo, errores\n    from agente_operaciones.agente import Agente, MENSAJE_DE_DISCULPA, MENSAJE_TRAS_PEDIDO\n    from agente_operaciones.config import Configuracion\nexcept Exception as e:  # el proyecto no tiene la forma esperada\n    print("RESULTADO " + json.dumps({"contrato": False, "contrato_detalle": f"No se pudo importar: {type(e).__name__}: {e}"}))\n    sys.exit(0)\n\nPEDIDO = {"cliente": "Marta Quintero", "items": [{"producto_id": "cuaderno-a4", "cantidad": 2}]}\nTEXTO_CLIENTE = "Soy Marta Quintero, mi teléfono es 809-555-0147, quiero ordenar papel para mi oficina"\n\n\ndef config(**cambios):\n    base = dict(groq_api_key=CLAVE, _env_file=None, pedido_minimo=5)\n    base.update(cambios)\n    return Configuracion(**base)\n\n\nclass Registros(logging.Handler):\n    def __init__(self):\n        super().__init__(logging.DEBUG)\n        self.registros = []\n\n    def emit(self, r):\n        self.registros.append(r)\n\n\ndef escenario(cliente, *mensajes, cfg=None, **extra):\n    """Devuelve (respuestas, agente, esperas, registros, texto_visible)."""\n    herramientas.PEDIDOS.clear()\n    esperas = []\n    cap = Registros()\n    lg = logging.getLogger("agente")\n    lg.addHandler(cap)\n    nivel = lg.level\n    lg.setLevel(logging.DEBUG)\n    pantalla = io.StringIO()\n    with contextlib.redirect_stdout(pantalla), contextlib.redirect_stderr(pantalla):\n        ag = Agente(cfg or config(), cliente, conversacion_id="caos0001", esperar=esperas.append)\n        respuestas = [ag.responder(m) for m in mensajes]\n    lg.removeHandler(cap)\n    lg.setLevel(nivel)\n    fmt = registro.FormatoJson()\n    lineas = [fmt.format(r) for r in cap.registros]\n    return respuestas, ag, esperas, cap.registros, pantalla.getvalue() + "\\n".join(lineas)\n\n\ndef seguro(clave, funcion):\n    try:\n        funcion()\n    except Exception as e:\n        marcar(clave, False, f"{type(e).__name__}: {e}")\n\n\n# --- contrato -------------------------------------------------------------------------------------\ndef contrato():\n    c = Configuracion(groq_api_key="x", _env_file=None)\n    campos = (c.timeout_segundos, c.max_intentos, c.espera_base, c.espera_maxima)\n    p_llamar = inspect.signature(modelo.llamar_modelo).parameters\n    p_agente = inspect.signature(Agente.__init__).parameters\n    ok = (\n        campos == (30, 3, 1.0, 20.0)\n        and all(n in p_llamar for n in ("contexto", "esperar", "aleatorio"))\n        and all(n in p_agente for n in ("cliente", "conversacion_id", "esperar"))\n        and issubclass(errores.ModeloNoDisponible, errores.ErrorDelModelo)\n        and issubclass(errores.SolicitudRechazada, errores.ErrorDelModelo)\n        and issubclass(errores.RespuestaInvalida, errores.ErrorDelModelo)\n        and "conversacion_id" in registro.CAMPOS and "mensaje_id" in registro.CAMPOS\n        and isinstance(MENSAJE_DE_DISCULPA, str) and isinstance(MENSAJE_TRAS_PEDIDO, str)\n    )\n    marcar("contrato", ok, f"campos={campos}")\n\n\nseguro("contrato", contrato)\nseguro("cliente_real", lambda: marcar("cliente_real", Agente(config()).cliente.max_retries == 0))\n\n\ndef caos_429_largo():\n    cl = Falso(fallo_http(429, retry_after=60), texto("hola"))\n    r, ag, esp, _, _ = escenario(cl, "hola")\n    marcar("429_largo", r[0] == MENSAJE_DE_DISCULPA and cl.llamadas == 1 and esp == [],\n           f"respuesta={r[0][:40]!r} llamadas={cl.llamadas} esperas={esp}")\n\n\ndef caos_429_corto():\n    cl = Falso(fallo_http(429, retry_after=5), texto("Hola"))\n    r, ag, esp, _, _ = escenario(cl, "hola")\n    marcar("429_corto", r[0] == "Hola" and len(esp) == 1 and esp[0] >= 5 and cl.llamadas == 2, f"esperas={esp}")\n\n\ndef caos_401():\n    cl = Falso(fallo_http(401), texto("x"))\n    r, ag, esp, _, _ = escenario(cl, "hola")\n    marcar("401", r[0] == MENSAJE_DE_DISCULPA and cl.llamadas == 1 and esp == []\n           and [m["role"] for m in ag.historial] == ["system"], f"llamadas={cl.llamadas}")\n\n\ndef caos_tras_consulta():\n    cl = Falso(pide("consultar_producto", {"nombre": "cuaderno"}), red(), red(), red())\n    r, ag, esp, _, _ = escenario(cl, "precio del cuaderno")\n    marcar("tras_consulta", r[0] == MENSAJE_DE_DISCULPA and herramientas.PEDIDOS == []\n           and [m["role"] for m in ag.historial] == ["system"], f"historial={[m[\'role\'] for m in ag.historial]}")\n\n\ndef caos_tras_pedido():\n    cl = Falso(pide("registrar_pedido", PEDIDO), red(), red(), red(), texto("Tu pedido sigue registrado"))\n    r, ag, esp, regs, visible = escenario(cl, TEXTO_CLIENTE, "¿llegó mi pedido?")\n    marcar("tras_pedido", r[0] == MENSAJE_TRAS_PEDIDO and len(herramientas.PEDIDOS) == 1\n           and r[1] == "Tu pedido sigue registrado", f"respuestas={[x[:30] for x in r]} pedidos={len(herramientas.PEDIDOS)}")\n    marcar("rastro", len(regs) >= 5 and all(\n        getattr(x, "conversacion_id", None) == "caos0001" and getattr(x, "mensaje_id", None) in (1, 2) for x in regs),\n        f"{len(regs)} registros")\n    filtrados = [s for s in SECRETOS if s in visible]\n    marcar("privacidad", not filtrados, f"aparece: {filtrados}")\n\n\ndef caos_no_duplica():\n    cl = Falso(pide("registrar_pedido", PEDIDO), red(), texto("Listo"))\n    r, ag, esp, _, _ = escenario(cl, "sí, confirmo")\n    marcar("no_duplica", r[0] == "Listo" and len(herramientas.PEDIDOS) == 1 and cl.llamadas == 3,\n           f"pedidos={len(herramientas.PEDIDOS)} llamadas={cl.llamadas}")\n\n\ndef caos_ultimo():\n    cl = Falso(red(), red(), red())\n    r, ag, esp, _, _ = escenario(cl, "hola")\n    marcar("ultimo_intento", r[0] == MENSAJE_DE_DISCULPA and cl.llamadas == 3 and len(esp) == 2, f"esperas={esp}")\n\n\ndef caos_espera():\n    cfg = config(max_intentos=4, espera_base=10, espera_maxima=15)\n    cl = Falso(red(), red(), red(), texto("Hola"))\n    r, ag, esp, _, _ = escenario(cl, "hola", cfg=cfg)\n    ok = (len(esp) == 3 and 10 <= esp[0] <= 12.5 + 1e-6 and 15 <= esp[1] <= 18.75 + 1e-6\n          and 15 <= esp[2] <= 18.75 + 1e-6 and r[0] == "Hola")\n    cfg2 = config(max_intentos=3)\n    cl2 = Falso(red(), red(), texto("Hola"))\n    r2, _, esp2, _, _ = escenario(cl2, "hola", cfg=cfg2)\n    ok = ok and len(esp2) == 2 and 1 <= esp2[0] <= 1.25 + 1e-6 and 2 <= esp2[1] <= 2.5 + 1e-6\n    marcar("espera_creciente", ok, f"esperas={esp} / {esp2}")\n\n\ndef caos_vacia():\n    cl = Falso(texto(None))\n    r, ag, esp, _, _ = escenario(cl, "hola")\n    cl2 = Falso(texto("   "))\n    r2, _, _, _, _ = escenario(cl2, "hola")\n    marcar("respuesta_vacia", bool(r[0].strip()) and bool(r2[0].strip()) and r[0] != "", f"respuestas={r!r} {r2!r}")\n    cl3 = Falso(pide("registrar_pedido", PEDIDO), texto(None))\n    r3, _, _, _, _ = escenario(cl3, "sí, confirmo")\n    marcar("respuesta_vacia_pedido", bool(r3[0].strip()) and "pedido" in r3[0].lower()\n           and len(herramientas.PEDIDOS) == 1, f"respuesta={r3[0][:50]!r}")\n\n\nfor nombre, f in [("429_largo", caos_429_largo), ("429_corto", caos_429_corto), ("401", caos_401),\n                  ("tras_consulta", caos_tras_consulta), ("tras_pedido", caos_tras_pedido),\n                  ("no_duplica", caos_no_duplica), ("ultimo_intento", caos_ultimo),\n                  ("espera_creciente", caos_espera), ("respuesta_vacia", caos_vacia)]:\n    seguro(nombre, f)\nprint("RESULTADO " + json.dumps(out))\n'

resultados = []


def revisar(nombre, condicion, ayuda=""):
    resultados.append((nombre, bool(condicion), ayuda))


def correr(comando, carpeta=None, tiempo=90, extra_env=None):
    entorno = {k: v for k, v in os.environ.items() if k != "GROQ_API_KEY"}
    entorno["PYTHONDONTWRITEBYTECODE"] = "1"
    entorno.update(extra_env or {})
    try:
        return subprocess.run(
            comando, cwd=carpeta or RAIZ, capture_output=True, text=True,
            timeout=tiempo, env=entorno,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(comando, 1, "", "Tiempo agotado")


def leer(ruta):
    p = RAIZ / ruta
    return p.read_text(encoding="utf-8") if p.exists() else ""


def copia_del_proyecto():
    carpeta = Path(tempfile.mkdtemp(prefix="caos_"))
    destino = carpeta / "p"
    shutil.copytree(RAIZ, destino, ignore=shutil.ignore_patterns(
        ".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".env"))
    if (RAIZ / ".venv").exists():
        os.symlink(RAIZ / ".venv", destino / ".venv")
    return carpeta, destino


# --- 1. Estructura -------------------------------------------------------------
for archivo in [
    "agente_operaciones/errores.py", "agente_operaciones/modelo.py",
    "agente_operaciones/registro.py", "agente_operaciones/diagnostico.py",
    "tests/falsos.py", "tests/test_modelo.py", "tests/test_registro.py",
    "tests/test_diagnostico.py", "simular_caida.py", "docs/incidente.md",
]:
    revisar(f"Existe {archivo}", (RAIZ / archivo).exists(), "Revisa la fase donde se crea.")
revisar("La skill tiene una sección de pruebas de fallos",
        "fallos" in leer(".github/skills/escribir-pruebas/SKILL.md").lower(), "Fase 7.")
revisar("Las instrucciones mencionan los registros",
        "registro" in leer(".github/copilot-instructions.md").lower(), "Fase 7.")

# --- 2. La suite ----------------------------------------------------------------
tr = correr(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider"])
revisar("uv run pytest termina en verde, sin clave ni red", tr.returncode == 0,
        (tr.stdout + tr.stderr)[-300:])
m = re.search(r"(\d+) passed", tr.stdout)
cuantas = int(m.group(1)) if m else 0
revisar(f"Hay al menos {MINIMO_PRUEBAS} pruebas (tienes {cuantas})", cuantas >= MINIMO_PRUEBAS)

# --- 3. Contrato, caos y registros (se ejecuta en una copia temporal) ----------------
carpeta, destino = copia_del_proyecto()
(destino / "_caos_driver.py").write_text(DRIVER, encoding="utf-8")
ejecucion = correr(["uv", "run", "python", "_caos_driver.py"], destino, tiempo=60)
datos = {}
for linea in ejecucion.stdout.splitlines():
    if linea.startswith("RESULTADO "):
        datos = json.loads(linea[len("RESULTADO "):])
shutil.rmtree(carpeta, ignore_errors=True)
if not datos:
    revisar("El agente se pudo ejecutar contra los escenarios de caos", False,
            (ejecucion.stdout + ejecucion.stderr)[-300:])
for clave, (nombre, ayuda) in {
    "contrato": ("Contrato: configuración, firmas y errores propios", "Revisa los nombres de la Fase 2 y 4."),
    "cliente_real": ("El cliente real no reintenta por su cuenta (max_retries=0)", "Fase 5."),
    "429_largo": ("Caos: 429 que pide esperar más del tope, el agente se rinde sin esperar", "Fase 4."),
    "429_corto": ("Caos: 429 con retry-after, espera al menos lo indicado", "Fase 4."),
    "401": ("Caos: clave inválida, una sola llamada y la disculpa", "Fase 4."),
    "tras_consulta": ("Caos: caída tras consultar, historial limpio y sin pedidos", "Fase 5."),
    "tras_pedido": ("Caos: caída tras registrar, avisa del pedido y queda uno solo", "Fase 5."),
    "no_duplica": ("Caos: un reintento no duplica el pedido", "Fase 5."),
    "ultimo_intento": ("Caos: tres fallos seguidos, no espera tras el último", "Fase 4."),
    "espera_creciente": ("Caos: la espera crece, respeta el tope y suma variación", "Fase 4."),
    "rastro": ("Los registros llevan conversacion_id y mensaje_id", "Fase 6."),
    "privacidad": ("Ninguna clave, nombre ni texto del cliente sale en registros ni en pantalla", "Fase 6."),
    "respuesta_vacia": ("Forense: si el modelo responde sin texto, el cliente recibe un mensaje", "Fase 8."),
    "respuesta_vacia_pedido": ("Forense: sin texto tras registrar, el mensaje habla del pedido", "Fase 8."),
}.items():
    r = datos.get(clave)
    revisar(nombre, r is True, f"{ayuda} {'' if r is not None else '(no se pudo comprobar)'} "
            f"{datos.get(clave + '_detalle', '')}")

# --- 4. Salud y caída simulada ------------------------------------------------------
salud = correr(["uv", "run", "python", "main.py", "--salud"],
               extra_env={"GROQ_API_KEY": CLAVE_FALSA})
try:
    info = json.loads(salud.stdout[salud.stdout.index("{"):])
except ValueError:
    info = {}
revisar("main.py --salud responde con ok y sin revelar la clave",
        info.get("ok") is True and CLAVE_FALSA not in salud.stdout, (salud.stdout + salud.stderr)[-250:])
sim = correr(["uv", "run", "python", "simular_caida.py"])
revisar("simular_caida.py muestra el reintento y la degradación",
        sim.returncode == 0 and "reintento" in sim.stdout and "respuesta_degradada" in sim.stdout,
        (sim.stdout + sim.stderr)[-250:])

# --- 5. Forense: el informe y la prueba --------------------------------------------------
informe = leer("docs/incidente.md")
etiquetas = ["Qué pasó", "Cómo se vio", "Qué sintió el cliente", "Qué se cambió"]
ok_informe = True
for i, et in enumerate(etiquetas):
    hallado = re.search(rf"^#+\s*{et}\s*$(.*?)(?=^#+\s|\Z)", informe, re.S | re.M)
    if not hallado or len(hallado.group(1).strip()) < 40:
        ok_informe = False
revisar("docs/incidente.md responde las cuatro preguntas (al menos 40 caracteres cada una)",
        ok_informe, "Cada título (## Qué pasó, ## Cómo se vio, ## Qué sintió el cliente, ## Qué se cambió) con su respuesta.")

carpeta, destino = copia_del_proyecto()
(destino / "agente_operaciones" / "agente.py").write_text(AGENTE_SIN_ARREGLO, encoding="utf-8")
sin = correr(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider"], destino)
shutil.rmtree(carpeta, ignore_errors=True)
revisar("Tu suite reproduce el incidente: falla con la versión sin arreglo del agente",
        sin.returncode != 0 and "Tiempo agotado" not in sin.stderr,
        "Escribe una prueba que falle cuando el modelo responde sin texto.")

# --- 6. Git ----------------------------------------------------------------------------
rama = correr(["git", "branch", "--show-current"]).stdout.strip()
revisar("Estás en la rama semana2-pruebas", rama == "semana2-pruebas", f"Rama actual: {rama}")
commits = correr(["git", "rev-list", "--count", "HEAD"]).stdout.strip()
revisar("Al menos 22 commits en la historia", commits.isdigit() and int(commits) >= 22,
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
