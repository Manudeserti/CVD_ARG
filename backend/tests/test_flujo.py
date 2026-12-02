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
import sys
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
BACKEND = Path(__file__).parents[1]
sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402
from utils import fotos, pagos  # noqa: E402

client = TestClient(app)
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
    """Registra un usuario nuevo y devuelve (id, headers con su token)."""
    email = f"{uuid4().hex[:8]}@test.com"
    r = client.post("/api/usuarios/", json={
        "email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"
    })
    assert r.status_code == 201, r.text
    if admin:
        sql("UPDATE usuarios SET rol = 'admin' WHERE email = %s", (email,))
    r = client.post("/api/usuarios/login", json={"email": email, "password": "clave-segura-123"})
    return r.json()["usuario"]["id"], {"Authorization": f"Bearer {r.json()['access_token']}"}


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
    if tipo == "venta" and not client.get("/api/cobros/", headers=headers).json()["vinculada"]:
        vincular(headers)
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


def reservar_y_pagar_comision(mp):
    """Devuelve (vendedor, comprador, publicación, operación, pago de la comisión)."""
    _, vendedor = usuario()
    _, comprador = usuario()
    pub = publicar(vendedor)
    compra = comprar(comprador, pub).json()
    return vendedor, comprador, pub, compra, pagar(mp, compra["id"])


RECLAMO = {"motivo": "no_era_lo_publicado", "detalle": "El buzo tenía un agujero en la manga."}


def estado_publicacion(publicacion_id):
    return sql("SELECT estado FROM publicaciones WHERE id = %s", (publicacion_id,))[0][0]


def test_venta_completa(mp):
    _, vendedor = usuario()
    _, comprador = usuario()
    _, otro = usuario()
    pub = publicar(vendedor)

    r = comprar(comprador, pub)
    assert r.status_code == 201
    compra = r.json()
    assert compra["comision_plataforma"] == "500.00"
    assert compra["qr_token"] is None # El código de entrega es solo de las donaciones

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

    # Cerrada la venta no hay nada que cancelar, reclamar ni extender
    assert accion("cancelar", comprador, compra["id"]).status_code == 400
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400
    assert accion("extender", comprador, compra["id"]).status_code == 400
    assert mp.reembolsos == []


def test_para_vender_hay_que_vincular_la_cuenta(mp):
    _, vendedor = usuario()
    _, otro = usuario()
    datos = {"titulo": "Buzo", "categoria": "indumentaria", "tipo": "venta", "precio": 100}
    assert client.post("/api/publicaciones/", headers=vendedor, json=datos).status_code == 400

    lugar = {"provincia": "Buenos Aires", "localidad": "Mar del Plata"}
    assert client.post("/api/cobros/vincular", headers=vendedor, json={**lugar, "localidad": "Inexistente"}).status_code == 400
    url = client.post("/api/cobros/vincular", headers=vendedor, json=lugar).json()["url"]
    state = parse_qs(urlparse(url).query)["state"][0]

    # El pedido es de quien lo empezó, no se puede falsificar y no sirve como sesión
    assert client.post("/api/cobros/autorizacion", headers=otro, json={"code": "x", "state": state}).status_code == 403
    sesion = vendedor["Authorization"].split()[1]
    assert client.post("/api/cobros/autorizacion", headers=vendedor, json={"code": "x", "state": sesion}).status_code == 400
    assert client.get("/api/cobros/", headers={"Authorization": f"Bearer {state}"}).status_code == 401

    assert client.post("/api/cobros/autorizacion", headers=vendedor, json={"code": "x", "state": state}).status_code == 200
    assert client.post("/api/publicaciones/", headers=vendedor, json=datos).status_code == 201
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


def test_no_se_reserva_si_el_vendedor_no_tiene_cuenta():
    vendedor_id, vendedor = usuario()
    _, comprador = usuario()
    pub = publicar(vendedor)
    sql("DELETE FROM cuentas_mp WHERE usuario_id = %s", (vendedor_id,))
    assert comprar(comprador, pub).status_code == 400
    assert estado_publicacion(pub) == "disponible"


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


def test_la_comision_se_devuelve_solo_si_cancela_el_vendedor(mp):
    _, otro = usuario()

    # Cancela el comprador: la pierde y el artículo vuelve al catálogo
    _, comprador, pub, compra, _ = reservar_y_pagar_comision(mp)
    assert accion("cancelar", otro, compra["id"]).status_code == 403
    assert accion("cancelar", comprador, compra["id"]).json()["estado_pago"] == "cancelado"
    assert mp.reembolsos == [] and estado_publicacion(pub) == "disponible"
    # Se arrepintió: no puede reclamar
    assert accion("reclamo", comprador, compra["id"], RECLAMO).status_code == 400

    # Cancela el vendedor: se devuelve
    vendedor, _, pub, compra, pago_id = reservar_y_pagar_comision(mp)
    mp.falla_devolver = True # Si Mercado Pago la rechaza, no cambia nada
    assert accion("cancelar", vendedor, compra["id"]).status_code == 502
    assert estado_de(compra) == "confirmado" and estado_publicacion(pub) == "reservado"
    mp.falla_devolver = False
    assert accion("cancelar", vendedor, compra["id"]).json()["estado_pago"] == "reembolsado"
    assert mp.reembolsos == [pago_id] and estado_publicacion(pub) == "disponible"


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
    dias = lambda: sql("SELECT round(extract(epoch FROM vence_el - now()) / 86400) FROM transacciones_escrow WHERE id = %s", (compra["id"],))[0][0]  # noqa: E731
    assert dias() == 7
    _, otro = usuario()
    assert accion("extender", otro, compra["id"]).status_code == 403
    assert accion("extender", comprador, compra["id"]).status_code == 200
    assert dias() == 14
    assert accion("extender", vendedor, compra["id"]).status_code == 400


def test_no_vino_y_reclamo_dentro_de_las_48_horas(mp):
    vendedor, comprador, pub, compra, _ = reservar_y_pagar_comision(mp)
    assert accion("no-vino", comprador, compra["id"]).status_code == 403
    assert accion("no-vino", vendedor, compra["id"]).status_code == 200
    assert estado_de(compra) == "no_vino" and estado_publicacion(pub) == "disponible" and mp.reembolsos == []

    ver = lambda: client.get("/api/transacciones/mis-transacciones", headers=comprador).json()[0]  # noqa: E731
    assert ver()["puede_reclamar"] is True
    sql("UPDATE transacciones_escrow SET fecha_cierre = now() - interval '49 hours' WHERE id = %s", (compra["id"],))
    assert ver()["puede_reclamar"] is False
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
    assert estado_de(compra) == "reembolsado" and mp.reembolsos == [pago_id]

    # El vendedor decide si vuelve a publicar
    _, otro = usuario()
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=otro).status_code == 403
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=vendedor).status_code == 200
    assert estado_publicacion(pub) == "disponible"
    assert client.put(f"/api/publicaciones/{pub}/republicar", headers=vendedor).status_code == 400


def test_reclamo_que_decide_el_administrador(mp):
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
    assert en_panel()[0]["respuesta"] == negar["respuesta"]
    assert client.get("/api/reclamos/", headers=comprador).status_code == 403
    assert resolver(comprador, True).status_code == 403
    assert resolver(admin, False).status_code == 200
    assert estado_de(compra) == "cancelado" and mp.reembolsos == [] and en_panel() == []
    assert resolver(admin, True).status_code == 404 # Ya resuelto

    # El vendedor no responde en 48 horas: le toca al administrador, y devuelve
    detalle = f"Detalle {uuid4()}"
    _, comprador, _, compra, pago_id = reservar_y_pagar_comision(mp)
    accion("reclamo", comprador, compra["id"], {**RECLAMO, "detalle": detalle})
    sql("UPDATE reclamos SET fecha_creacion = now() - interval '49 hours' WHERE transaccion_id = %s", (compra["id"],))
    reclamo_id = en_panel()[0]["id"]
    assert resolver(admin, True).status_code == 200
    assert estado_de(compra) == "reembolsado" and mp.reembolsos == [pago_id]

    # Nadie resuelve un reclamo de su propia operación
    _, comprador, _, compra, _ = reservar_y_pagar_comision(mp)
    accion("reclamo", comprador, compra["id"], RECLAMO)
    sql("UPDATE reclamos SET fecha_creacion = now() - interval '49 hours' WHERE transaccion_id = %s", (compra["id"],))
    reclamo_id = sql("SELECT id::text FROM reclamos WHERE transaccion_id = %s", (compra["id"],))[0][0]
    sql("UPDATE usuarios SET rol = 'admin' WHERE id = %s", (compra["comprador_id"],))
    email = sql("SELECT email FROM usuarios WHERE id = %s", (compra["comprador_id"],))[0][0]
    token = client.post("/api/usuarios/login", json={"email": email, "password": "clave-segura-123"}).json()["access_token"]
    assert resolver({"Authorization": f"Bearer {token}"}, True).status_code == 403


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
    _, comprador = usuario()

    vencer = lambda t: sql("UPDATE transacciones_escrow SET vence_el = now() - interval '1 minute' WHERE id = %s", (t["id"],))  # noqa: E731

    # Venta con la comisión pagada y el plazo vencido: no se devuelve y el artículo queda en pausa
    pub_pagada = publicar(vendedor)
    pagada = comprar(comprador, pub_pagada).json()
    pagar(mp, pagada["id"])
    vencer(pagada)

    # Con un QR recién mostrado se espera: pueden estar pagando en este momento
    en_encuentro = comprar(comprador, publicar(vendedor)).json()
    pagar(mp, en_encuentro["id"])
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
    assert client.get("/api/transacciones/vencer", headers=comprador).status_code == 403

    assert client.get("/api/transacciones/vencer", headers=CRON).status_code == 200
    estado = lambda t: sql("SELECT estado_pago FROM transacciones_escrow WHERE id = %s", (t["id"],))[0][0]  # noqa: E731
    assert estado(pagada) == "vencido" and mp.reembolsos == []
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
    client.post("/api/usuarios/", json={"email": email, "nombre": "Test", "apellido": "Usuario", "password": "clave-segura-123"})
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
    r = client.post("/api/usuarios/", json={"email": f"{uuid4().hex[:8]}@test.com", "nombre": "Test", "apellido": "Usuario", "password": "x" * 73})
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


def test_cors_permite_solo_el_frontend():
    pedir = lambda origen: client.options("/api/publicaciones/", headers={  # noqa: E731
        "Origin": origen, "Access-Control-Request-Method": "GET"}).headers.get("access-control-allow-origin")
    assert pedir("http://localhost:5173") == "http://localhost:5173"
    assert pedir("https://otro-sitio.test") is None


def test_catalogo_paginado():
    _, vendedor = usuario()
    colegio = institucion(provincia="Tierra del Fuego", ciudad="Ushuaia")
    publicadas = {publicar(vendedor, institucion_id=colegio) for _ in range(3)}

    pagina = lambda offset: [p["id"] for p in client.get(  # noqa: E731
        f"/api/publicaciones/?institucion_id={colegio}&limit=2&offset={offset}").json()]
    primera, segunda = pagina(0), pagina(2)
    assert len(primera) == 2 and len(segunda) == 1
    assert set(primera) | set(segunda) == publicadas
