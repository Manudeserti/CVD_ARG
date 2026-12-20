"""
Tests de punta a punta del flujo de compra, pago, donación, cancelación y vencimiento.
Mercado Pago se reemplaza por un doble en memoria: los tests no hacen llamadas reales.

Corren contra un Postgres de prueba (NUNCA contra Supabase: borran todo).
    docker run -d --name cvd-test-db -e POSTGRES_PASSWORD=test -e POSTGRES_DB=cvd_test -p 5433:5432 postgres:16-alpine
    $env:TEST_DATABASE_URL = "postgresql://postgres:test@localhost:5433/cvd_test"
    pip install -r requirements-dev.txt
    pytest
"""
import hashlib
import hmac
import os
import re
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import psycopg2
import pytest

TEST_DB = os.getenv("TEST_DATABASE_URL")
if not TEST_DB:
    pytest.skip("Definí TEST_DATABASE_URL para correr estos tests", allow_module_level=True)

# Tienen que estar definidas antes de importar la app (load_dotenv no pisa variables ya existentes)
os.environ["DATABASE_URL"] = TEST_DB
os.environ["SECRET_KEY"] = "clave-solo-para-tests-de-32-bytes-o-mas"
os.environ["MP_WEBHOOK_SECRET"] = "secreto-webhook-de-prueba"
os.environ["CRON_SECRET"] = "secreto-cron-de-prueba"
os.environ["MP_QR_WEBHOOK_SECRET"] = "secreto-webhook-qr-de-prueba"
os.environ["MP_QR_CLIENT_ID"] = "123"
os.environ["CLAVE_CIFRADO"] = "clave-de-cifrado-solo-para-tests"
os.environ["FRONTEND_URL"] = "https://frontend.test"
os.environ["SUPABASE_URL"] = "https://proyecto.supabase.co"
BACKEND = Path(__file__).parents[1]
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402
from utils import fotos, pagos  # noqa: E402

client = TestClient(app)
CREAR_CAJA = pagos.crear_caja  # la real, antes de que el doble la reemplace
CRON = {"Authorization": f"Bearer {os.environ['CRON_SECRET']}"}


class MercadoPagoFalso:
    """Reemplaza las llamadas a la API de Mercado Pago y registra lo que se le pidió."""
    def __init__(self):
        self.montos = {}       # transacción -> monto de la preferencia
        self.pagos = {}        # pago_id -> respuesta de GET /v1/payments
        self.reembolsos = []   # pago_id de cada devolución
        self.ordenes = {}      # orden_id -> respuesta de GET /v1/orders (QR de cobro)
        self.falla_devolver = False
        self.renovaciones = 0
        self.cuenta_de_prueba = True

    def crear_preferencia(self, transaccion_id, titulo, monto):
        self.montos[transaccion_id] = monto
        return f"https://mercadopago.test/checkout?ref={transaccion_id}"

    def obtener_pago(self, pago_id):
        return self.pagos[pago_id]

    def reembolsar(self, pago_id, clave_idempotencia):
        if self.falla_devolver:
            raise RuntimeError("401 devolución rechazada")
        self.reembolsos.append(pago_id)

    def pedir_token(self, **datos):
        self.renovaciones += "refresh_token" in datos
        return {"access_token": f"token-{uuid4().hex}", "refresh_token": "renovar", "expires_in": 15552000, "user_id": 77}

    def es_cuenta_de_prueba(self, token):
        return self.cuenta_de_prueba

    def ubicar(self, provincia, localidad):
        return None if localidad == "Inexistente" else {"lat": -38, "lon": -57.5}

    def crear_caja(self, token, mp_user_id, provincia, localidad, centro):
        return "CAJA1"

    def crear_orden_qr(self, token, caja_id, transaccion_id, monto):
        orden_id = f"ORD{len(self.ordenes)}"
        self.ordenes[orden_id] = {"status": "created", "external_reference": f"{transaccion_id}_abc", "total_amount": f"{monto:.2f}"}
        return orden_id, f"qr-{orden_id}"

    def obtener_orden(self, token, orden_id):
        return self.ordenes[orden_id]

    def cancelar_orden(self, token, orden_id):
        if self.ordenes[orden_id]["status"] != "created":
            raise RuntimeError("409 orden ya pagada")
        self.ordenes[orden_id]["status"] = "canceled"


@pytest.fixture(autouse=True)
def mp(monkeypatch):
    falso = MercadoPagoFalso()
    for nombre in ("crear_preferencia", "obtener_pago", "reembolsar", "pedir_token", "es_cuenta_de_prueba", "ubicar",
                   "crear_caja", "crear_orden_qr", "obtener_orden", "cancelar_orden"):
        monkeypatch.setattr(pagos, nombre, getattr(falso, nombre))
    return falso


def sql(query, params=()):
    conexion = psycopg2.connect(TEST_DB)
    with conexion, conexion.cursor() as cursor:
        cursor.execute(query, params)
        resultado = cursor.fetchall() if cursor.description else None
    conexion.close()
    return resultado


@pytest.fixture(scope="module", autouse=True)
def base_limpia():
    sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    sql((BACKEND / "database" / "schema.sql").read_text(encoding="utf-8"))


def usuario(admin=False):
    """Registra un usuario nuevo y devuelve (id, headers con su cookie de sesión)."""
    email = f"{uuid4().hex[:8]}@test.com"
    r = client.post("/api/usuarios/", json={
        "acepta_privacidad": True, "email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"
    })
    assert r.status_code == 201, r.text
    if admin:
        sql("UPDATE usuarios SET rol = 'admin' WHERE email = %s", (email,))
    r = client.post("/api/usuarios/login", json={"email": email, "password": "clave-segura-123"})
    return r.json()["usuario"]["id"], {"Cookie": f"sesion={token_de(r)}"}


def token_de(respuesta):
    """El JWT que el login dejó en la cookie (el cliente de prueba no reenvía cookies Secure por http)."""
    return re.search(r"sesion=([^;]+)", respuesta.headers["set-cookie"]).group(1)


def institucion(provincia="Buenos Aires", ciudad="Mar del Plata"):
    return sql(
        "INSERT INTO instituciones (nombre, ciudad, provincia) VALUES ('Colegio Test', %s, %s) RETURNING id",
        (ciudad, provincia)
    )[0][0]


def vincular(headers):
    """El vendedor vincula su cuenta de Mercado Pago."""
    r = client.post("/api/cobros/vincular", headers=headers, json={"provincia": "Buenos Aires", "localidad": "Mar del Plata"})
    assert r.status_code == 200, r.text
    state = parse_qs(urlparse(r.json()["url"]).query)["state"][0]
    r = client.post("/api/cobros/autorizacion", headers=headers, json={"code": "TG-1", "state": state})
    assert r.status_code == 200, r.text


def publicar(headers, tipo="venta", precio=10000, institucion_id=None):
    r = client.post("/api/publicaciones/", headers=headers, json={
        "titulo": "Buzo del colegio", "categoria": "indumentaria", "talle": "10",
        "tipo": tipo, "precio": precio, "institucion_id": institucion_id
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


def comprar(headers, publicacion_id):
    return client.post("/api/transacciones/", headers=headers, json={"publicacion_id": publicacion_id})


def avisar_pago(pago_id, secreto=None):
    """Envía el webhook tal como lo firma Mercado Pago."""
    ts, request_id = "1700000000", uuid4().hex
    manifest = f"id:{pago_id};request-id:{request_id};ts:{ts};"
    firma = hmac.new((secreto or os.environ["MP_WEBHOOK_SECRET"]).encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return client.post(
        f"/api/pagos/webhook?data.id={pago_id}&type=payment",
        headers={"x-signature": f"ts={ts},v1={firma}", "x-request-id": request_id},
        json={"type": "payment", "data": {"id": pago_id}}
    )


def pagar(mp, transaccion_id):
    """El comprador paga en Mercado Pago y llega el webhook de pago aprobado."""
    pago_id = str(len(mp.pagos) + 1000)
    mp.pagos[pago_id] = {"id": int(pago_id), "status": "approved", "external_reference": transaccion_id}
    assert avisar_pago(pago_id).status_code == 200
    return pago_id


def accion(nombre, headers, transaccion_id, datos=None):
    return client.post(f"/api/transacciones/{transaccion_id}/{nombre}", headers=headers, json=datos)


def avisar_qr(mp, orden_id, secreto=None, referencia=None):
    """Webhook del QR de cobro. El id se firma en minúsculas, como indica Mercado Pago."""
    ts, request_id = "1700000000", uuid4().hex
    manifest = f"id:{orden_id.lower()};request-id:{request_id};ts:{ts};"
    firma = hmac.new((secreto or os.environ["MP_QR_WEBHOOK_SECRET"]).encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return client.post(
        f"/api/pagos/webhook-qr?data.id={orden_id}&type=order",
        headers={"x-signature": f"ts={ts},v1={firma}", "x-request-id": request_id},
        json={"data": {"id": orden_id, "external_reference": referencia or mp.ordenes[orden_id]["external_reference"]}}
    )


def ultima_orden(mp):
    return list(mp.ordenes)[-1]


def estado_de(transaccion):
    return sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (transaccion["id"],))[0][0]


def reservar_y_pagar_comision(mp, ver_contacto=True):
    """Devuelve (vendedor, comprador, publicación, operación, pago de la comisión)."""
    _, vendedor = usuario()
    vincular(vendedor)
    _, comprador = usuario()
    pub = publicar(vendedor)
    compra = comprar(comprador, pub).json()
    pago_id = pagar(mp, compra["id"])
    if ver_contacto:
        assert accion("ver-contacto", comprador, compra["id"]).status_code == 200
    return vendedor, comprador, pub, compra, pago_id


def foto_de(usuario_id):
    return f"{os.environ['SUPABASE_URL']}/storage/v1/object/public/publicaciones/{usuario_id}/{uuid4()}.jpg"


def ver_contacto(headers, compra):
    return client.get(f"/api/transacciones/{compra['id']}/contacto", headers=headers).status_code


def mia(headers):
    """La última operación del usuario, como la ve en su lista."""
    return client.get("/api/transacciones/mis-transacciones", headers=headers).json()[0]


def reputacion(publicacion_id):
    r = client.get(f"/api/publicaciones/{publicacion_id}").json()
    return r["ventas_concretadas"], r["ventas_fallidas"]


def plazo_en_horas(compra):
    return sql("SELECT round(extract(epoch FROM vence_el - now()) / 3600) FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0]


RECLAMO = {"motivo": "vendedor_no_fue", "detalle": "Lo esperé una hora y no apareció."}


def estado_publicacion(publicacion_id):
    return sql("SELECT estado FROM publicaciones WHERE id = %s", (publicacion_id,))[0][0]


def test_venta_completa(mp):
    _, vendedor = usuario()
    _, comprador = usuario()
    _, otro = usuario()
    vincular(vendedor)
    pub = publicar(vendedor)

    r = comprar(comprador, pub)
    assert r.status_code == 201
    compra = r.json()
    assert compra["comision_plataforma"] == "500.00"
    assert compra["qr_token"] is None # El código de entrega aparece recién al ver el contacto

    # Nadie más puede comprar un artículo reservado
    assert comprar(otro, pub).status_code == 400

    # Sin la comisión pagada: ni QR de cobro ni datos de contacto
    assert accion("qr", vendedor, compra["id"]).status_code == 400
    assert client.get(f"/api/transacciones/{compra['id']}/contacto", headers=comprador).status_code == 400

    # Solo el comprador obtiene el link de pago, y es por la comisión
    assert accion("pago", vendedor, compra["id"]).status_code == 403
    r = accion("pago", comprador, compra["id"])
    assert r.status_code == 200 and compra["id"] in r.json()["url_pago"]
    assert str(mp.montos[compra["id"]]) == "500.00"

    pago_id = pagar(mp, compra["id"])
    assert sql("SELECT estado_pago, id_pago_externo FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0] == ("confirmado", pago_id)
    assert accion("pago", comprador, compra["id"]).status_code == 400

    # Con la comisión pagada todavía nadie ve el contacto del otro, ni se puede cobrar, extender o reclamar
    assert plazo_en_horas(compra) == 24
    assert ver_contacto(comprador, compra) == ver_contacto(vendedor, compra) == 400
    assert mia(comprador)["qr_token"] is None and mia(comprador)["contacto_visto"] is False
    for nombre, quien, datos in (("qr", vendedor, None), ("no-vino", vendedor, None), ("extender", comprador, None), ("reclamo", comprador, RECLAMO)):
        assert accion(nombre, quien, compra["id"], datos).status_code == 400

    # Solo el comprador lo habilita, y desde ahí corren los 7 días. Tocarlo otra vez no alarga el plazo
    assert accion("ver-contacto", vendedor, compra["id"]).status_code == 403
    assert accion("ver-contacto", comprador, compra["id"]).status_code == 200
    assert plazo_en_horas(compra) == 7 * 24
    sql("UPDATE transacciones_escrow SET vence_el = vence_el - interval '1 day' WHERE id = %s", (compra["id"],))
    accion("ver-contacto", comprador, compra["id"])
    assert plazo_en_horas(compra) == 6 * 24

    for parte in (comprador, vendedor):
        assert client.get(f"/api/transacciones/{compra['id']}/contacto", headers=parte).json()["email"].endswith("@test.com")
    assert client.get(f"/api/transacciones/{compra['id']}/contacto", headers=otro).status_code == 403

    # Solo el vendedor ve el QR de cobro, por el precio completo. Pedirlo de nuevo devuelve el mismo
    assert accion("qr", comprador, compra["id"]).status_code == 403
    qr = accion("qr", vendedor, compra["id"]).json()
    assert accion("qr", vendedor, compra["id"]).json()["qr"] == qr["qr"]
    orden = ultima_orden(mp)
    assert mp.ordenes[orden]["total_amount"] == "10000.00"

    # Un aviso sin pago no cierra la venta
    assert avisar_qr(mp, orden).json()["status"] == "ignorado"
    assert estado_de(compra) == "confirmado"

    mp.ordenes[orden]["status"] = "processed"
    assert avisar_qr(mp, orden, secreto="otro").status_code == 401
    assert avisar_qr(mp, orden).json()["status"] == "ok"
    assert avisar_qr(mp, orden).status_code == 200 # Los reintentos no cambian nada
    assert estado_de(compra) == "concretado" and estado_publicacion(pub) == "vendido"

    assert reputacion(pub) == (1, 0)

    # Cerrada la venta no hay nada que cancelar, reclamar ni extender
    assert accion("cancelar", comprador, compra["id"]).status_code == 400
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400
    assert accion("extender", comprador, compra["id"]).status_code == 400
    assert mp.reembolsos == []


def test_vincular_la_cuenta(mp):
    _, vendedor = usuario()
    _, otro = usuario()
    lugar = {"provincia": "Buenos Aires", "localidad": "Mar del Plata"}
    assert client.post("/api/cobros/vincular", headers=vendedor, json={**lugar, "localidad": "Inexistente"}).status_code == 400
    url = client.post("/api/cobros/vincular", headers=vendedor, json=lugar).json()["url"]
    state = parse_qs(urlparse(url).query)["state"][0]

    # El pedido es de quien lo empezó, no se puede falsificar y no sirve como sesión
    assert client.post("/api/cobros/autorizacion", headers=otro, json={"code": "x", "state": state}).status_code == 403
    sesion = vendedor["Cookie"].split("=", 1)[1]
    assert client.post("/api/cobros/autorizacion", headers=vendedor, json={"code": "x", "state": sesion}).status_code == 400
    assert client.get("/api/cobros/", headers={"Cookie": f"sesion={state}"}).status_code == 401

    assert client.post("/api/cobros/autorizacion", headers=vendedor, json={"code": "x", "state": state}).status_code == 200
    assert client.get("/api/cobros/", headers=vendedor).json()["vinculada"] is True
    # Los tokens se guardan cifrados
    assert all(b"token-" not in bytes(fila[0]) for fila in sql("SELECT access_token FROM cuentas_mp"))


def test_en_prueba_no_se_vinculan_cuentas_reales(mp, monkeypatch):
    _, vendedor = usuario()
    mp.cuenta_de_prueba = False
    monkeypatch.setenv("MP_QR_PRUEBA", "1")
    url = client.post("/api/cobros/vincular", headers=vendedor, json={"provincia": "Buenos Aires", "localidad": "Mar del Plata"}).json()["url"]
    pedido = {"code": "x", "state": parse_qs(urlparse(url).query)["state"][0]}
    r = client.post("/api/cobros/autorizacion", headers=vendedor, json=pedido)
    assert r.status_code == 400 and "cuentas de prueba" in r.json()["detail"]
    assert client.get("/api/cobros/", headers=vendedor).json()["vinculada"] is False
    mp.cuenta_de_prueba = True
    assert client.post("/api/cobros/autorizacion", headers=vendedor, json=pedido).status_code == 200


def test_venta_en_efectivo_sin_cuenta_vinculada(mp):
    _, vendedor = usuario()
    _, comprador = usuario()
    pub = publicar(vendedor)
    compra = comprar(comprador, pub).json()
    pagar(mp, compra["id"])
    codigo = {"qr_token": sql("SELECT qr_token::text FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0]}
    entregar = lambda quien: client.post("/api/transacciones/entregar", headers=quien, json=codigo).status_code  # noqa: E731

    # Antes de ver el contacto el código no sirve; después lo ve solo el comprador y lo escanea solo el vendedor
    assert entregar(vendedor) == 400
    accion("ver-contacto", comprador, compra["id"])
    assert mia(comprador)["qr_token"] == codigo["qr_token"] and mia(vendedor)["qr_token"] is None
    assert accion("qr", vendedor, compra["id"]).status_code == 400 # Sin cuenta no hay QR de cobro
    assert entregar(comprador) == 403
    assert entregar(vendedor) == 200
    assert estado_de(compra) == "concretado" and estado_publicacion(pub) == "vendido" and reputacion(pub) == (1, 0)
    assert entregar(vendedor) == 400
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400 and mp.reembolsos == []


def test_no_se_cobra_dos_veces_en_efectivo_y_con_qr(mp):
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    codigo = {"qr_token": mia(comprador)["qr_token"]}
    accion("qr", vendedor, compra["id"])
    orden = mp.ordenes[ultima_orden(mp)]
    orden["status"] = "processed"
    assert client.post("/api/transacciones/entregar", headers=vendedor, json=codigo).status_code == 409
    orden["status"] = "created"
    assert client.post("/api/transacciones/entregar", headers=vendedor, json=codigo).status_code == 200
    assert orden["status"] == "canceled"


def test_el_token_del_vendedor_se_renueva_antes_de_vencer(mp):
    vendedor, _, _, compra, _ = reservar_y_pagar_comision(mp)
    sql("UPDATE cuentas_mp SET token_vence = now() + interval '3 days' WHERE usuario_id = %s", (compra["vendedor_id"],))
    assert accion("qr", vendedor, compra["id"]).status_code == 200
    accion("qr", vendedor, compra["id"])
    assert mp.renovaciones == 1


def test_qr_vencido_se_genera_de_nuevo_salvo_que_ya_se_haya_pagado(mp):
    vendedor, _, pub, compra, _ = reservar_y_pagar_comision(mp)
    accion("qr", vendedor, compra["id"])
    primera = ultima_orden(mp)
    vencer_qr = lambda: sql("UPDATE transacciones_escrow SET orden_vence = now() - interval '1 hour' WHERE id = %s", (compra["id"],))  # noqa: E731

    vencer_qr()
    assert accion("qr", vendedor, compra["id"]).json()["qr"] != f"qr-{primera}"

    # Se pagó el segundo y el aviso nunca llegó: al pedir otro QR se detecta y se cierra la venta
    mp.ordenes[ultima_orden(mp)]["status"] = "processed"
    vencer_qr()
    assert accion("qr", vendedor, compra["id"]).json()["pagado"] is True
    assert estado_de(compra) == "concretado" and estado_publicacion(pub) == "vendido"


def test_el_cobro_tiene_que_ser_de_esa_operacion_y_por_ese_monto(mp):
    vendedor, _, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("qr", vendedor, compra["id"])
    orden = ultima_orden(mp)
    mp.ordenes[orden] |= {"status": "processed", "total_amount": "1.00"}
    assert avisar_qr(mp, orden).json()["status"] == "ignorado"
    # Una orden pagada de otra venta no cierra esta, aunque el cuerpo del aviso diga que sí
    mp.ordenes[orden] |= {"total_amount": "10000.00", "external_reference": f"{uuid4()}_abc"}
    assert avisar_qr(mp, orden, referencia=f"{compra['id']}_abc").json()["status"] == "ignorado"
    assert avisar_qr(mp, orden, referencia="cualquier-cosa").json()["status"] == "ignorado"
    assert estado_de(compra) == "confirmado"


def test_cancelar_antes_de_ver_el_contacto_devuelve_la_comision(mp):
    _, otro = usuario()

    # Se arrepiente el comprador: sin motivo ni formulario, pero no puede volver a reservar ese artículo
    _, comprador, pub, compra, pago_id = reservar_y_pagar_comision(mp, ver_contacto=False)
    assert accion("cancelar", otro, compra["id"]).status_code == 403
    mp.falla_devolver = True # Si Mercado Pago la rechaza, no cambia nada
    assert accion("cancelar", comprador, compra["id"]).status_code == 502
    assert estado_de(compra) == "confirmado" and estado_publicacion(pub) == "reservado"
    mp.falla_devolver = False
    assert accion("cancelar", comprador, compra["id"]).json()["estado_pago"] == "arrepentido"
    assert mp.reembolsos == [pago_id] and estado_publicacion(pub) == "disponible" and reputacion(pub) == (0, 0)
    assert accion("ver-contacto", comprador, compra["id"]).status_code == 400
    assert comprar(comprador, pub).status_code == 400
    assert comprar(otro, pub).status_code == 201

    # Cancela el vendedor: se devuelve sola, no suma una fallida y el comprador puede volver a reservar
    vendedor, comprador, pub, compra, pago_id = reservar_y_pagar_comision(mp, ver_contacto=False)
    assert accion("cancelar", vendedor, compra["id"]).json()["estado_pago"] == "reembolsado"
    assert mp.reembolsos[-1] == pago_id and reputacion(pub) == (0, 0)
    assert comprar(comprador, pub).status_code == 201


def test_cancelar_despues_de_ver_el_contacto(mp):
    # Cancela el comprador: la pierde y no puede reclamar
    _, comprador, pub, compra, _ = reservar_y_pagar_comision(mp)
    assert accion("cancelar", comprador, compra["id"]).json()["estado_pago"] == "cancelado"
    assert estado_publicacion(pub) == "disponible"
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400

    # Cancela el vendedor: no se devuelve sola, el comprador la tiene que pedir y al vendedor le cuenta como fallida
    vendedor, comprador, pub, compra, pago_id = reservar_y_pagar_comision(mp)
    accion("qr", vendedor, compra["id"]) # Anulado al cancelar: no impide pedir la devolución
    assert accion("cancelar", vendedor, compra["id"]).json()["estado_pago"] == "cancelo_vendedor"
    assert mp.reembolsos == [] and estado_publicacion(pub) == "disponible" and mia(comprador)["puede_reclamar"] is True
    pedido = {"motivo": "vendedor_cancelo", "detalle": "Me avisó que ya lo había vendido."}
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400 # Ese motivo no corresponde
    mp.falla_devolver = True
    assert accion("reclamo", comprador, compra["id"], pedido).status_code == 502
    assert estado_de(compra) == "cancelo_vendedor" and mia(comprador)["reclamo"] is None
    mp.falla_devolver = False
    assert accion("reclamo", comprador, compra["id"], pedido).json()["estado_pago"] == "reembolsado"
    assert mp.reembolsos == [pago_id] and reputacion(pub) == (0, 1)
    assert accion("reclamo", comprador, compra["id"], pedido).status_code == 400

    # Pasadas 48 horas ya no, y ese motivo no sirve si el vendedor no canceló
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    assert accion("reclamo", comprador, compra["id"], pedido).status_code == 400
    accion("cancelar", vendedor, compra["id"])
    sql("UPDATE transacciones_escrow SET fecha_cierre = now() - interval '49 hours' WHERE id = %s", (compra["id"],))
    assert accion("reclamo", comprador, compra["id"], pedido).status_code == 400


def test_reclamar_que_no_era_lo_publicado_exige_una_foto_propia(mp):
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    reclamo = {"motivo": "no_era_lo_publicado", "detalle": "El buzo tenía un agujero en la manga."}
    assert accion("reclamo", comprador, compra["id"], reclamo).status_code == 422
    assert accion("reclamo", comprador, compra["id"], {**reclamo, "foto": foto_de(compra["vendedor_id"])}).status_code == 400
    foto = foto_de(compra["comprador_id"])
    assert accion("reclamo", comprador, compra["id"], {**reclamo, "foto": foto}).status_code == 201
    assert mia(vendedor)["reclamo"]["foto"] == foto


def test_no_se_cancela_con_un_pago_de_qr_en_curso(mp):
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("qr", vendedor, compra["id"])
    orden = ultima_orden(mp)
    mp.ordenes[orden]["status"] = "processed" # Pagó y el aviso todavía no llegó
    for nombre, quien, datos in (("cancelar", vendedor, None), ("cancelar", comprador, None),
                                 ("no-vino", vendedor, None), ("reclamo", comprador, RECLAMO)):
        assert accion(nombre, quien, compra["id"], datos).status_code == 409
    assert estado_de(compra) == "confirmado" and mp.reembolsos == []

    # Con el QR sin pagar, cancelar lo anula
    vendedor, _, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("qr", vendedor, compra["id"])
    assert accion("cancelar", vendedor, compra["id"]).status_code == 200
    assert mp.ordenes[ultima_orden(mp)]["status"] == "canceled"


def test_extender_una_sola_vez(mp):
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    assert plazo_en_horas(compra) == 7 * 24
    _, otro = usuario()
    assert accion("extender", otro, compra["id"]).status_code == 403
    assert accion("extender", comprador, compra["id"]).status_code == 200
    assert plazo_en_horas(compra) == 14 * 24
    assert accion("extender", vendedor, compra["id"]).status_code == 400


def test_no_vino_y_reclamo_dentro_de_las_48_horas(mp):
    vendedor, comprador, pub, compra, _ = reservar_y_pagar_comision(mp)
    assert accion("no-vino", comprador, compra["id"]).status_code == 403
    assert accion("no-vino", vendedor, compra["id"]).status_code == 200
    assert estado_de(compra) == "no_vino" and estado_publicacion(pub) == "disponible" and mp.reembolsos == []

    assert mia(comprador)["puede_reclamar"] is True
    sql("UPDATE transacciones_escrow SET fecha_cierre = now() - interval '49 hours' WHERE id = %s", (compra["id"],))
    assert mia(comprador)["puede_reclamar"] is False
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400

    # En plazo se puede, y el artículo que ya volvió al catálogo no se toca
    sql("UPDATE transacciones_escrow SET fecha_cierre = now() - interval '47 hours' WHERE id = %s", (compra["id"],))
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 201
    assert estado_publicacion(pub) == "disponible"


def test_reclamo_que_el_vendedor_confirma(mp):
    vendedor, comprador, pub, compra, pago_id = reservar_y_pagar_comision(mp)
    assert accion("reclamo", vendedor, compra["id"], RECLAMO).status_code == 403
    assert accion("reclamo", comprador, compra["id"], {**RECLAMO, "detalle": "corto"}).status_code == 422
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 201
    assert estado_de(compra) == "en_reclamo" and estado_publicacion(pub) == "pausada"
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400
    assert accion("qr", vendedor, compra["id"]).status_code == 400

    assert accion("reclamo/responder", comprador, compra["id"], {"confirma": True}).status_code == 403
    assert accion("reclamo/responder", vendedor, compra["id"], {"confirma": True}).status_code == 200
    assert estado_de(compra) == "reembolsado" and mp.reembolsos == [pago_id] and reputacion(pub) == (0, 1)

    # El vendedor decide si vuelve a publicar
    _, otro = usuario()
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=otro).status_code == 403
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=vendedor).status_code == 200
    assert estado_publicacion(pub) == "disponible"
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=vendedor).status_code == 400


def test_reclamo_que_niega_el_vendedor(mp):
    _, admin = usuario(admin=True)
    en_panel = lambda: [r for r in client.get("/api/reclamos/", headers=admin).json() if r["detalle"] == detalle]  # noqa: E731

    # El vendedor lo niega: decide el administrador, y no devuelve
    detalle = f"Detalle {uuid4()}"
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("reclamo", comprador, compra["id"], {**RECLAMO, "detalle": detalle})
    assert en_panel() == [] # El vendedor todavía está en plazo
    reclamo_id = sql("SELECT id::text FROM reclamos WHERE transaccion_id = %s", (compra["id"],))[0][0]
    resolver = lambda quien, devolver: client.post(f"/api/reclamos/{reclamo_id}/resolver", headers=quien, json={"devolver": devolver})  # noqa: E731
    assert resolver(admin, True).status_code == 400
    assert accion("reclamo/responder", vendedor, compra["id"], {"confirma": False}).status_code == 422
    negar = {"confirma": False, "respuesta": "El buzo estaba en perfecto estado."}
    assert accion("reclamo/responder", vendedor, compra["id"], negar).status_code == 200
    assert accion("reclamo/responder", vendedor, compra["id"], {"confirma": True}).status_code == 400
    en_el_panel = en_panel()[0]
    assert en_el_panel["respuesta"] == negar["respuesta"] and (en_el_panel["reclamos_previos"], en_el_panel["fallidas"]) == (0, 0)
    assert client.get("/api/reclamos/", headers=comprador).status_code == 403
    assert resolver(comprador, True).status_code == 403
    assert resolver(admin, False).status_code == 200
    assert estado_de(compra) == "cancelado" and mp.reembolsos == [] and en_panel() == []
    assert resolver(admin, True).status_code == 404 # Ya resuelto

    # Segundo reclamo del mismo comprador, contra un vendedor que ya tiene una fallida: el panel muestra los antecedentes
    detalle = f"Detalle {uuid4()}"
    vendedor, _, _, fallida, _ = reservar_y_pagar_comision(mp)
    accion("cancelar", vendedor, fallida["id"])
    sql("INSERT INTO reclamos (transaccion_id, motivo, detalle, devuelta) VALUES (%s, 'vendedor_cancelo', 'x', true)", (fallida["id"],))
    compra = comprar(comprador, publicar(vendedor)).json()
    pago_id = pagar(mp, compra["id"])
    accion("ver-contacto", comprador, compra["id"])
    accion("reclamo", comprador, compra["id"], {**RECLAMO, "detalle": detalle})
    accion("reclamo/responder", vendedor, compra["id"], negar)
    en_el_panel = en_panel()[0]
    assert (en_el_panel["reclamos_previos"], en_el_panel["fallidas"]) == (1, 1)
    reclamo_id = en_el_panel["id"]
    assert resolver(admin, True).status_code == 200
    assert estado_de(compra) == "reembolsado" and mp.reembolsos == [pago_id]

    # Nadie resuelve un reclamo de su propia operación
    vendedor, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("reclamo", comprador, compra["id"], RECLAMO)
    accion("reclamo/responder", vendedor, compra["id"], negar)
    reclamo_id = sql("SELECT id::text FROM reclamos WHERE transaccion_id = %s", (compra["id"],))[0][0]
    sql("UPDATE usuarios SET rol = 'admin' WHERE id = %s", (compra["comprador_id"],))
    email = sql("SELECT email FROM usuarios WHERE id = %s", (compra["comprador_id"],))[0][0]
    r = client.post("/api/usuarios/login", json={"email": email, "password": "clave-segura-123"})
    assert resolver({"Cookie": f"sesion={token_de(r)}"}, True).status_code == 403


def test_reclamo_sin_respuesta_se_devuelve_solo(mp):
    vencer = lambda: client.get("/api/transacciones/vencer", headers=CRON).status_code  # noqa: E731
    vendedor, comprador, pub, compra, pago_id = reservar_y_pagar_comision(mp)
    accion("reclamo", comprador, compra["id"], RECLAMO)
    assert vencer() == 200 and estado_de(compra) == "en_reclamo" # Todavía está en plazo
    sql("UPDATE reclamos SET fecha_creacion = now() - interval '49 hours' WHERE transaccion_id = %s", (compra["id"],))
    negar = {"confirma": False, "respuesta": "El buzo estaba en perfecto estado."}
    assert accion("reclamo/responder", vendedor, compra["id"], negar).status_code == 400 # Ya es tarde para negarlo

    mp.falla_devolver = True # Se reintenta al día siguiente
    assert vencer() == 200 and estado_de(compra) == "en_reclamo"
    mp.falla_devolver = False
    assert vencer() == 200 and estado_de(compra) == "reembolsado" and reputacion(pub) == (0, 1)
    assert pago_id in mp.reembolsos and vencer() == 200 and mp.reembolsos.count(pago_id) == 1


def test_donacion_sin_pago():
    _, donante = usuario()
    _, receptor = usuario()
    pub = publicar(donante, tipo="donacion", precio=0)

    compra = comprar(receptor, pub).json()
    assert compra["comision_plataforma"] == "0.00" and compra["qr_token"]
    # Quien dona nunca ve el código de entrega
    assert client.get("/api/transacciones/mis-transacciones", headers=donante).json()[0]["qr_token"] is None
    assert client.post("/api/transacciones/entregar", headers=receptor, json={"qr_token": compra["qr_token"]}).status_code == 403
    assert client.get(f"/api/transacciones/{compra['id']}/contacto", headers=receptor).status_code == 200

    r = client.post("/api/transacciones/entregar", headers=donante, json={"qr_token": compra["qr_token"]})
    assert r.status_code == 200
    assert estado_publicacion(pub) == "vendido"


def test_webhook_rechaza_firmas_falsas_y_es_idempotente(mp, monkeypatch):
    _, vendedor = usuario()
    _, comprador = usuario()
    compra = comprar(comprador, publicar(vendedor)).json()
    mp.pagos["555"] = {"id": 555, "status": "approved", "external_reference": compra["id"]}

    assert avisar_pago("555", secreto="otro-secreto").status_code == 401

    # Si falta la clave en el servidor, se rechaza el aviso en lugar de fallar con 500
    secreto = os.environ["MP_WEBHOOK_SECRET"]
    monkeypatch.delenv("MP_WEBHOOK_SECRET")
    assert avisar_pago("555", secreto=secreto).status_code == 401
    monkeypatch.setenv("MP_WEBHOOK_SECRET", secreto)
    assert sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0] == "pendiente"

    # Mercado Pago reintenta: el mismo aviso dos veces no cambia nada la segunda vez
    assert avisar_pago("555").status_code == 200
    assert avisar_pago("555").status_code == 200
    assert sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0] == "confirmado"


def test_pago_tardio_de_una_reserva_vencida_se_devuelve(mp):
    _, vendedor = usuario()
    _, comprador = usuario()
    compra = comprar(comprador, publicar(vendedor)).json()
    assert client.post(f"/api/transacciones/{compra['id']}/cancelar", headers=comprador).json()["estado_pago"] == "cancelado"

    pago_id = pagar(mp, compra["id"])
    assert mp.reembolsos == [pago_id]
    assert sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0] == "reembolsado"


def test_pagar_dos_veces_la_comision_devuelve_la_segunda(mp):
    _, comprador, _, compra, primero = reservar_y_pagar_comision(mp)
    segundo = pagar(mp, compra["id"])
    assert mp.reembolsos == [segundo]
    # Cancelada por el comprador, un reintento del primer aviso no le devuelve la comisión
    accion("cancelar", comprador, compra["id"])
    assert avisar_pago(primero).status_code == 200
    assert mp.reembolsos == [segundo] and estado_de(compra) == "cancelado"


def test_vencimientos(mp):
    _, vendedor = usuario()
    vincular(vendedor)
    _, comprador = usuario()

    vencer = lambda t: sql("UPDATE transacciones_escrow SET vence_el = now() - interval '1 minute' WHERE id = %s", (t["id"],))  # noqa: E731

    # Venta con el contacto visto y el plazo vencido: no se devuelve y el artículo queda en pausa
    pub_pagada = publicar(vendedor)
    pagada = comprar(comprador, pub_pagada).json()
    pagar(mp, pagada["id"])
    accion("ver-contacto", comprador, pagada["id"])
    vencer(pagada)

    # Venta con la comisión pagada y el contacto sin ver: se devuelve
    pub_sin_ver = publicar(vendedor)
    sin_ver = comprar(comprador, pub_sin_ver).json()
    pago_sin_ver = pagar(mp, sin_ver["id"])
    vencer(sin_ver)

    # Con un QR recién mostrado se espera: pueden estar pagando en este momento
    en_encuentro = comprar(comprador, publicar(vendedor)).json()
    pagar(mp, en_encuentro["id"])
    accion("ver-contacto", comprador, en_encuentro["id"])
    accion("qr", vendedor, en_encuentro["id"])
    vencer(en_encuentro)

    # Venta reservada con la comisión sin pagar: se cancela
    pub_impaga = publicar(vendedor)
    impaga = comprar(comprador, pub_impaga).json()
    vencer(impaga)

    # Donación dentro del plazo
    donacion = comprar(comprador, publicar(vendedor, tipo="donacion", precio=0)).json()
    assert sql("SELECT round(extract(epoch FROM vence_el - now()) / 3600) FROM transacciones_escrow WHERE id = %s", (donacion["id"],))[0][0] == 96

    # Donación vencida
    donacion_vieja = comprar(comprador, publicar(vendedor, tipo="donacion", precio=0)).json()
    vencer(donacion_vieja)

    # Solo el cron de Vercel puede ejecutarlo
    # La sesión de un usuario no sirve: hace falta la clave de la tarea programada
    assert client.get("/api/transacciones/vencer", headers=comprador).status_code == 401

    assert client.get("/api/transacciones/vencer", headers=CRON).status_code == 200
    estado = lambda t: sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (t["id"],))[0][0]  # noqa: E731
    assert estado(pagada) == "vencido" and estado(sin_ver) == "arrepentido" and mp.reembolsos == [pago_sin_ver]
    assert estado_publicacion(pub_sin_ver) == "disponible" and comprar(comprador, pub_sin_ver).status_code == 400
    assert estado(en_encuentro) == "confirmado"
    assert estado(impaga) == "cancelado"
    assert estado(donacion) == "pendiente"
    assert estado(donacion_vieja) == "cancelado"
    assert estado_publicacion(pub_pagada) == "pausada" and estado_publicacion(pub_impaga) == "disponible"
    assert accion("reclamo", comprador, pagada["id"], RECLAMO).status_code == 201


def test_catalogo_filtros_y_baja():
    _, admin = usuario(admin=True)
    _, vendedor = usuario()
    _, comprador = usuario()

    # Solo un admin gestiona instituciones
    nueva = {"nombre": "Escuela N° 1", "ciudad": "Rosario", "provincia": "Santa Fe"}
    assert client.post("/api/instituciones/", headers=vendedor, json=nueva).status_code == 403
    assert client.post("/api/instituciones/", headers=admin, json=nueva).status_code == 201
    assert all(i["provincia"] == "Santa Fe" for i in client.get("/api/instituciones/?provincia=santa fe").json())

    cordoba = institucion(provincia="Córdoba", ciudad="Villa María")
    pub = publicar(vendedor, institucion_id=cordoba)
    otra = publicar(vendedor, institucion_id=institucion(provincia="Mendoza", ciudad="Mendoza"))

    ids = [p["id"] for p in client.get("/api/publicaciones/?provincia=Córdoba").json()]
    assert pub in ids and otra not in ids

    # Una publicación reservada no aparece en el catálogo ni se puede dar de baja
    comprar(comprador, otra)
    assert otra not in [p["id"] for p in client.get("/api/publicaciones/").json()]
    assert client.delete(f"/api/publicaciones/{otra}", headers=vendedor).status_code == 400

    # Solo el dueño da de baja; después desaparece del catálogo y de "mis publicaciones"
    assert client.delete(f"/api/publicaciones/{pub}", headers=comprador).status_code == 403
    assert client.delete(f"/api/publicaciones/{pub}", headers=vendedor).status_code == 200
    assert pub not in [p["id"] for p in client.get("/api/publicaciones/").json()]
    assert pub not in [p["id"] for p in client.get("/api/publicaciones/mias", headers=vendedor).json()]


def test_tope_de_donaciones_pendientes():
    _, donante = usuario()
    _, receptor = usuario()

    pedidas = [comprar(receptor, publicar(donante, tipo="donacion", precio=0)).json() for _ in range(3)]
    cuarta = publicar(donante, tipo="donacion", precio=0)
    assert comprar(receptor, cuarta).status_code == 400

    # Al cancelar una se libera un lugar
    client.post(f"/api/transacciones/{pedidas[0]['id']}/cancelar", headers=receptor)
    assert comprar(receptor, cuarta).status_code == 201

    # Las ventas no tienen tope
    assert all(comprar(receptor, publicar(donante)).status_code == 201 for _ in range(4))


def test_login_se_bloquea_temporalmente():
    email = f"{uuid4().hex[:8]}@test.com"
    client.post("/api/usuarios/", json={"acepta_privacidad": True, "email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"})
    login = lambda password, mail=email: client.post("/api/usuarios/login", json={"email": mail, "password": password})  # noqa: E731

    # El email no distingue mayúsculas
    assert login("clave-segura-123", email.upper()).status_code == 200

    assert all(login("incorrecta").status_code == 401 for _ in range(5))
    # Bloqueada: ni con la contraseña correcta
    assert login("clave-segura-123").status_code == 429

    # Pasado el bloqueo vuelve a funcionar
    sql("UPDATE usuarios SET bloqueado_hasta = now() - interval '1 minute' WHERE email = %s", (email,))
    assert login("clave-segura-123").status_code == 200


def test_validaciones_de_datos():
    _, admin = usuario(admin=True)
    _, vendedor = usuario()
    publicar_con = lambda **datos: client.post("/api/publicaciones/", headers=vendedor, json={  # noqa: E731
        "titulo": "Buzo del colegio", "categoria": "indumentaria", **datos})

    # Precios
    assert publicar_con(tipo="donacion", precio=-5).status_code == 422
    assert publicar_con(tipo="venta", precio=0).status_code == 400
    assert publicar_con(tipo="venta", precio=1_000_000_000).status_code == 422
    with pytest.raises(psycopg2.errors.CheckViolation):
        sql("UPDATE publicaciones SET precio = 0 WHERE tipo = 'venta'")

    # Contraseñas de más de 72 bytes: error claro en el registro, credenciales incorrectas en el login
    r = client.post("/api/usuarios/", json={"acepta_privacidad": True, "email": f"{uuid4().hex[:8]}@test.com", "nombre": "Test", "apellido": "Usuario", "password": "x" * 73})
    assert r.status_code == 422
    assert client.post("/api/usuarios/login", json={"email": "nadie@test.com", "password": "x" * 80}).status_code == 401

    # Errores del pedido, no del servidor
    assert publicar_con(tipo="venta", precio=100, institucion_id=999999).status_code == 400
    con_publicaciones = institucion()
    publicar(vendedor, institucion_id=con_publicaciones)
    assert client.delete(f"/api/instituciones/{con_publicaciones}", headers=admin).status_code == 409


def test_fotos_de_publicaciones(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://proyecto.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "clave-de-prueba")
    respuesta_storage = httpx.Response(200, json={"token": "token-firmado"})
    monkeypatch.setattr(fotos.httpx, "post", lambda url, **kwargs: respuesta_storage)

    _, vendedor = usuario()
    _, otro = usuario()
    pedir = lambda tipo, headers=vendedor: client.post(  # noqa: E731
        "/api/publicaciones/fotos", headers=headers, json={"tipo_archivo": tipo})
    publicar_con = lambda urls, headers=vendedor: client.post("/api/publicaciones/", headers=headers, json={  # noqa: E731
        "titulo": "Buzo con foto", "categoria": "indumentaria", "tipo": "donacion", "imagenes_urls": urls})

    assert pedir("image/jpeg", headers={}).status_code == 401
    assert pedir("application/pdf").status_code == 422

    r = pedir("image/jpeg")
    assert r.status_code == 200, r.text
    assert r.json()["url_subida"].endswith("?token=token-firmado")
    url = r.json()["url_publica"]

    creada = publicar_con([url])
    assert creada.status_code == 201, creada.text
    assert creada.json()["imagenes_urls"] == [url]

    # Solo fotos propias, con el formato exacto, y hasta 5
    carpeta = url.rsplit("/", 1)[0]
    assert publicar_con([url], headers=otro).status_code == 400
    assert publicar_con(["https://otro-sitio.test/foto.jpg"]).status_code == 400
    assert publicar_con([f"{carpeta}/../{uuid4()}.jpg"]).status_code == 400
    assert publicar_con([f"{carpeta}/{uuid4()}.svg"]).status_code == 400
    assert publicar_con([url] * 6).status_code == 422

    respuesta_storage.status_code = 500
    assert pedir("image/png").status_code == 502


def test_colegios_a_pedido():
    _, dueno = usuario()
    _, admin = usuario(admin=True)
    _, otro = usuario()
    colegio = {"nombre": "Colegio Nuevo", "ciudad": "Tandil", "provincia": "Buenos Aires"}

    def publicar_pidiendo_colegio():
        r = client.post("/api/publicaciones/", headers=dueno, json={
            "titulo": "Buzo sin colegio", "categoria": "indumentaria", "tipo": "donacion", "colegio_nuevo": colegio})
        assert r.status_code == 201, r.text
        assert r.json()["estado"] == "pendiente_colegio"
        solicitud = next(s for s in client.get("/api/instituciones/solicitudes", headers=admin).json()
                         if s["publicacion_id"] == r.json()["id"])
        return r.json()["id"], solicitud["id"]

    def mia(pub):
        return next(p for p in client.get("/api/publicaciones/mias", headers=dueno).json() if p["id"] == pub)

    resolver = lambda sol, **datos: client.post(f"/api/instituciones/solicitudes/{sol}/resolver", headers=admin, json=datos)  # noqa: E731
    en_catalogo = lambda pub: pub in [p["id"] for p in client.get("/api/publicaciones/?limit=100").json()]  # noqa: E731

    assert client.get("/api/instituciones/solicitudes", headers=otro).status_code == 403
    assert client.post("/api/publicaciones/", headers=dueno, json={
        "titulo": "Con los dos", "categoria": "utiles", "tipo": "donacion",
        "institucion_id": institucion(), "colegio_nuevo": colegio}).status_code == 400

    # Aceptada: se crea el colegio y se publica. Mientras tanto no se ve ni se puede reservar
    pub, sol = publicar_pidiendo_colegio()
    assert not en_catalogo(pub)
    _, comprador = usuario()
    assert comprar(comprador, pub).status_code == 400
    assert resolver(sol, resultado="aceptada").status_code == 200
    assert en_catalogo(pub)
    creado = mia(pub)["institucion_id"]
    assert sql("SELECT nombre FROM instituciones WHERE id = %s", (creado,))[0][0] == "Colegio Nuevo"
    assert resolver(sol, resultado="aceptada").status_code == 409

    # Duplicada: se asigna el colegio correcto, se publica y se avisa con cuál quedó
    pub, sol = publicar_pidiendo_colegio()
    assert resolver(sol, resultado="duplicada").status_code == 400
    assert resolver(sol, resultado="duplicada", institucion_id=999999).status_code == 400
    assert resolver(sol, resultado="duplicada", institucion_id=creado).status_code == 200
    assert en_catalogo(pub)
    assert mia(pub)["institucion_id"] == creado and "Colegio Nuevo" in mia(pub)["aviso"]
    assert "aviso" not in client.get(f"/api/publicaciones/{pub}").json()

    # Rechazada: queda en borrador y solo su dueño puede elegir otro colegio
    pub, sol = publicar_pidiendo_colegio()
    assert resolver(sol, resultado="rechazada").status_code == 200
    assert mia(pub)["estado"] == "borrador" and mia(pub)["aviso"]
    assert not en_catalogo(pub)
    elegir = lambda headers, inst: client.put(f"/api/publicaciones/{pub}/institucion", headers=headers, json={"institucion_id": inst})  # noqa: E731
    assert elegir(otro, creado).status_code == 403
    assert elegir(dueno, 999999).status_code == 400
    assert elegir(dueno, creado).status_code == 200
    assert en_catalogo(pub) and mia(pub)["aviso"] is None
    assert elegir(dueno, creado).status_code == 400

    # Si el dueño la dio de baja mientras esperaba, resolver no la revive
    pub, sol = publicar_pidiendo_colegio()
    assert client.delete(f"/api/publicaciones/{pub}", headers=dueno).status_code == 200
    assert resolver(sol, resultado="aceptada").status_code == 200
    assert sql("SELECT estado FROM publicaciones WHERE id = %s", (pub,))[0][0] == "baja"


def test_historial_trae_datos_del_articulo():
    _, vendedor = usuario()
    _, comprador = usuario()
    pub = publicar(vendedor, tipo="donacion", precio=0)
    assert comprar(comprador, pub).status_code == 201
    fila = client.get("/api/transacciones/mis-transacciones", headers=vendedor).json()[0]
    assert fila["titulo"] == "Buzo del colegio" and fila["tipo"] == "donacion" and fila["imagen"] is None
    assert fila["qr_token"] is None


def test_la_sesion_viaja_en_una_cookie_protegida():
    email = f"{uuid4().hex[:8]}@test.com"
    client.post("/api/usuarios/", json={"acepta_privacidad": True, "email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"})
    r = client.post("/api/usuarios/login", json={"email": email, "password": "clave-segura-123"})
    # JavaScript nunca ve el token: no viene en el cuerpo y la cookie es httpOnly
    assert "access_token" not in r.json() and r.json()["usuario"]["nombre"] == "Test"
    cookie = r.headers["set-cookie"].lower()
    assert all(x in cookie for x in ("httponly", "secure", "samesite=lax", "path=/api", "max-age=7200"))
    sesion = {"Cookie": f"sesion={token_de(r)}"}
    assert client.get("/api/usuarios/mi-perfil", headers=sesion).status_code == 200
    assert client.get("/api/usuarios/mi-perfil").status_code == 401

    # Una página de otro sitio no puede modificar datos, aunque el navegador mandara la cookie
    pedido = {"publicacion_id": str(uuid4())}
    ajeno = client.post("/api/transacciones/", headers={**sesion, "Origin": "https://otro-sitio.test"}, json=pedido)
    assert ajeno.status_code == 403
    propio = client.post("/api/transacciones/", headers={**sesion, "Origin": "https://frontend.test"}, json=pedido)
    assert propio.status_code != 403

    # Cerrar la sesión borra la cookie
    assert "max-age=0" in client.post("/api/usuarios/logout").headers["set-cookie"].lower()


def test_catalogo_paginado():
    _, vendedor = usuario()
    colegio = institucion(provincia="Tierra del Fuego", ciudad="Ushuaia")
    publicadas = {publicar(vendedor, institucion_id=colegio) for _ in range(3)}

    pagina = lambda offset: [p["id"] for p in client.get(  # noqa: E731
        f"/api/publicaciones/?institucion_id={colegio}&limit=2&offset={offset}").json()]
    primera, segunda = pagina(0), pagina(2)
    assert len(primera) == 2 and len(segunda) == 1
    assert set(primera) | set(segunda) == publicadas


def test_el_admin_solo_gestiona_y_queda_registrado():
    _, admin = usuario(admin=True)
    _, vendedor = usuario()
    pub = publicar(vendedor)

    # No publica, no compra ni vincula cobros
    datos = {"titulo": "Guardapolvo", "categoria": "indumentaria", "tipo": "venta", "precio": 1000, "institucion_id": institucion()}
    assert client.post("/api/publicaciones/", headers=admin, json=datos).status_code == 403
    assert client.post("/api/transacciones/", headers=admin, json={"publicacion_id": pub}).status_code == 403
    assert client.post("/api/cobros/vincular", headers=admin, json={"provincia": "Buenos Aires", "localidad": "Mar del Plata"}).status_code == 403

    # Lo que hace queda en el registro, con su autor; los demás no lo ven
    nueva = client.post("/api/instituciones/", headers=admin, json={"nombre": "Escuela N° 9", "ciudad": "Tandil", "provincia": "Buenos Aires"}).json()["data"]
    client.delete(f"/api/instituciones/{nueva['id']}", headers=admin)
    registro = client.get("/api/admin/registro", headers=admin).json()
    assert [a["accion"] for a in registro[:2]] == ["Borró un colegio", "Creó un colegio"]
    assert "Escuela N° 9" in registro[0]["detalle"]
    assert client.get("/api/admin/registro", headers=vendedor).status_code == 403


def test_no_se_compra_el_articulo_propio():  # CP-32
    _, vendedor = usuario()
    pub = publicar(vendedor)
    r = comprar(vendedor, pub)
    assert r.status_code == 400 and "propio" in r.json()["detail"]
    assert estado_publicacion(pub) == "disponible"


def test_dos_reservas_simultaneas_solo_una_se_concreta():  # CP-33
    _, vendedor = usuario()
    compradores = [usuario()[1] for _ in range(2)]
    pub = publicar(vendedor)
    largada, codigos = threading.Barrier(2), []

    def reservar(headers):
        cliente = TestClient(app)  # un cliente por hilo: dos pedidos en paralelo de verdad
        largada.wait()
        codigos.append(cliente.post("/api/transacciones/", headers=headers, json={"publicacion_id": pub}).status_code)

    hilos = [threading.Thread(target=reservar, args=(h,)) for h in compradores]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert sorted(codigos) == [201, 400]
    assert sql("SELECT count(*) FROM transacciones_escrow WHERE publicacion_id = %s", (pub,))[0][0] == 1


def test_un_error_interno_no_muestra_detalles(mp, monkeypatch, caplog):  # CP-34
    _, vendedor = usuario()
    _, comprador = usuario()
    compra = comprar(comprador, publicar(vendedor)).json()

    def falla(*_):
        raise RuntimeError("detalle-interno: token APP_USR-123 en /var/task/utils/pagos.py")
    monkeypatch.setattr(pagos, "crear_preferencia", falla)
    r = accion("pago", comprador, compra["id"])
    assert r.status_code == 502
    assert r.json() == {"detail": "Mercado Pago no respondió correctamente"}
    assert "detalle-interno" in caplog.text  # queda en el log del servidor


def test_la_contrasena_se_guarda_con_hash():  # CP-62
    email = f"{uuid4().hex[:8]}@test.com"
    r = client.post("/api/usuarios/", json={"acepta_privacidad": True, "email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"})
    assert r.status_code == 201 and "password" not in r.text
    guardada = sql("SELECT password_hash FROM usuarios WHERE email = %s", (email,))[0][0]
    assert guardada.startswith("$2b$") and "clave-segura-123" not in guardada


def test_la_sucursal_va_al_centro_de_la_localidad(monkeypatch):  # CP-63
    enviados = []

    class Respuesta:
        status_code, is_error = 201, False
        def json(self):
            return {"id": 1}

    monkeypatch.setattr(httpx, "post", lambda url, **kw: enviados.append(kw["json"]) or Respuesta())
    CREAR_CAJA("token", 77, "Buenos Aires", "Mar del Plata", {"lat": -38.0, "lon": -57.55})
    lugar = enviados[0]["location"]
    assert (lugar["latitude"], lugar["longitude"]) == (-38.0, -57.55)
    assert (lugar["street_name"], lugar["street_number"], lugar["city_name"]) == ("Centro", "0", "Mar del Plata")


# --- Privacidad, cuenta y botón de arrepentimiento ---

def registrar(email, password="clave-segura-123", **extra):
    return client.post("/api/usuarios/", json={"email": email, "nombre": "Test", "apellido": "Usuario", "password": password, **extra})


def ingresar(email, password="clave-segura-123"):
    return client.post("/api/usuarios/login", json={"email": email, "password": password})


def test_el_registro_exige_aceptar_la_politica_de_privacidad():  # CP-64
    email = f"{uuid4().hex[:8]}@test.com"
    assert registrar(email).status_code == 422
    assert registrar(email, acepta_privacidad=False).status_code == 422
    assert registrar(email, acepta_privacidad=True).status_code == 201
    assert sql("SELECT acepto_privacidad_en IS NOT NULL FROM usuarios WHERE email = %s", (email,))[0][0]


def test_modificar_los_datos_y_la_contrasena():  # CP-65
    email = f"{uuid4().hex[:8]}@test.com"
    registrar(email, acepta_privacidad=True)
    sesion = {"Cookie": f"sesion={token_de(ingresar(email))}"}
    r = client.put("/api/usuarios/mi-cuenta", headers=sesion, json={"nombre": "Ana", "apellido": "Pérez", "telefono": "223 555-0000"})
    assert r.status_code == 200 and r.json()["usuario"]["nombre"] == "Ana"
    assert client.get("/api/usuarios/mi-cuenta", headers=sesion).json() == {"email": email, "nombre": "Ana", "apellido": "Pérez", "telefono": "223 555-0000"}
    cambio = lambda actual: client.post("/api/usuarios/mi-cuenta/password", headers=sesion, json={"actual": actual, "nueva": "otra-clave-456"})
    assert cambio("equivocada").status_code == 400
    assert cambio("clave-segura-123").status_code == 200
    assert ingresar(email).status_code == 401
    assert ingresar(email, "otra-clave-456").status_code == 200


def test_borrar_la_cuenta_la_anonimiza(mp):  # CP-66
    email = f"{uuid4().hex[:8]}@test.com"
    registrar(email, acepta_privacidad=True)
    uid = ingresar(email).json()["usuario"]["id"]
    sesion = {"Cookie": f"sesion={token_de(ingresar(email))}"}
    vincular(sesion)
    pub = publicar(sesion)
    borrar = lambda password: client.post("/api/usuarios/mi-cuenta/borrar", headers=sesion, json={"password": password})
    assert borrar("equivocada").status_code == 400
    assert borrar("clave-segura-123").status_code == 200
    assert estado_publicacion(pub) == "baja"
    assert sql("SELECT count(*) FROM cuentas_mp WHERE usuario_id = %s", (uid,))[0][0] == 0
    nombre, correo, telefono = sql("SELECT nombre || ' ' || apellido, email, telefono FROM usuarios WHERE id = %s", (uid,))[0]
    assert (nombre, telefono) == ("Cuenta borrada", None) and correo != email
    assert ingresar(email).status_code == 401
    # La sesión que quedó abierta en otro dispositivo ya no publica
    r = client.post("/api/publicaciones/", headers=sesion, json={"titulo": "Buzo", "categoria": "indumentaria", "tipo": "donacion", "precio": 0})
    assert r.status_code == 401
    # El correo queda libre
    assert registrar(email, acepta_privacidad=True).status_code == 201


def test_no_se_borra_la_cuenta_con_una_operacion_en_curso(mp):  # CP-67
    vendedor, comprador, pub, compra, _ = reservar_y_pagar_comision(mp)
    for sesion in (vendedor, comprador):
        r = client.post("/api/usuarios/mi-cuenta/borrar", headers=sesion, json={"password": "clave-segura-123"})
        assert r.status_code == 400 and "en curso" in r.json()["detail"]
    _, admin = usuario(admin=True)
    assert client.post("/api/usuarios/mi-cuenta/borrar", headers=admin, json={"password": "clave-segura-123"}).status_code == 403


def test_boton_de_arrepentimiento():  # CP-68
    r = client.post("/api/arrepentimientos/", json={"email": "Alguien@Test.com", "detalle": "Pagué la comisión del buzo y me arrepentí."})
    assert r.status_code == 201
    codigo = r.json()["codigo"]
    assert re.fullmatch(r"ARR-[0-9A-F]{8}", codigo)
    _, comun = usuario()
    assert client.get("/api/arrepentimientos/", headers=comun).status_code == 403
    _, admin = usuario(admin=True)
    pedido = next(p for p in client.get("/api/arrepentimientos/", headers=admin).json() if p["codigo"] == codigo)
    assert pedido["email"] == "alguien@test.com"
    r = client.post(f"/api/arrepentimientos/{pedido['id']}/atender", headers=admin, json={"respuesta": "Comisión devuelta el mismo día."})
    assert r.status_code == 200
    assert all(p["codigo"] != codigo for p in client.get("/api/arrepentimientos/", headers=admin).json())
    assert client.post(f"/api/arrepentimientos/{pedido['id']}/atender", headers=admin, json={"respuesta": "Otra vez."}).status_code == 404
    assert any(codigo in a["detalle"] for a in client.get("/api/admin/registro", headers=admin).json())

