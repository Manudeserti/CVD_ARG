"""
Integración con la API de Mercado Pago.
- La comisión se cobra en la cuenta de CVD, con Checkout Pro (MP_ACCESS_TOKEN).
- El precio lo cobra el vendedor en su propia cuenta, con un QR presencial (token que obtiene al vincularla por OAuth).
Se usa httpx en lugar del SDK oficial: son pocas operaciones REST y así no sumamos otra dependencia.
"""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from uuid import uuid4

import httpx

API_MP = "https://api.mercadopago.com"
API_GEOREF = "https://apis.datos.gob.ar/georef/api"
PLAZO_PAGO_HORAS = 24 # Después de esto la preferencia vence y la reserva sin pagar se libera
MINUTOS_QR = 15


def _headers(extra: dict = None, token: str = None) -> dict:
    """Sin token usa la cuenta de CVD; con token, la del vendedor."""
    return {"Authorization": f"Bearer {token or os.environ['MP_ACCESS_TOKEN']}", **(extra or {})}


def _verificar(respuesta: httpx.Response) -> None:
    """Como raise_for_status, pero con el mensaje de Mercado Pago, que explica el motivo del rechazo."""
    if respuesta.is_error:
        raise RuntimeError(f"{respuesta.status_code} {respuesta.text}")


def crear_preferencia(transaccion_id: str, titulo: str, monto) -> str:
    """
    Crea la preferencia de pago y devuelve la URL de Checkout Pro a la que se redirige al comprador.
    El id de la transacción viaja como external_reference para reconocerla cuando llegue el webhook.
    """
    vence = datetime.now(timezone.utc) + timedelta(hours=PLAZO_PAGO_HORAS)
    preferencia = {
        "items": [{
            "id": transaccion_id,
            "title": titulo,
            "quantity": 1,
            "currency_id": "ARS",
            "unit_price": float(monto)
        }],
        "external_reference": transaccion_id,
        # Sin efectivo (Rapipago, Pago Fácil): se acredita tarde y la reserva vence a las 24 horas
        "payment_methods": {"excluded_payment_types": [{"id": "ticket"}]},
        "notification_url": f"{os.environ['BACKEND_URL']}/api/pagos/webhook",
        "expires": True,
        "expiration_date_to": vence.isoformat(timespec="milliseconds")
    }

    # Mientras no exista el frontend publicado no hay a dónde volver después de pagar
    frontend = os.getenv("FRONTEND_URL")
    if frontend:
        url_vuelta = f"{frontend}/transacciones/{transaccion_id}"
        preferencia["back_urls"] = {"success": url_vuelta, "failure": url_vuelta, "pending": url_vuelta}
        preferencia["auto_return"] = "approved"

    respuesta = httpx.post(f"{API_MP}/checkout/preferences", headers=_headers(), json=preferencia, timeout=15)
    _verificar(respuesta)
    return respuesta.json()["init_point"]


def obtener_pago(pago_id: str) -> dict:
    """Consulta un pago directamente a Mercado Pago. Nunca confiamos en el cuerpo del webhook."""
    respuesta = httpx.get(f"{API_MP}/v1/payments/{pago_id}", headers=_headers(), timeout=15)
    _verificar(respuesta)
    return respuesta.json()


def reembolsar(pago_id: str, clave_idempotencia: str) -> None:
    """
    Devuelve el total del pago al comprador.
    La clave de idempotencia hace que reintentar la misma devolución no la duplique.
    """
    respuesta = httpx.post(
        f"{API_MP}/v1/payments/{pago_id}/refunds",
        headers=_headers({"X-Idempotency-Key": clave_idempotencia}),
        json={},
        timeout=15
    )
    _verificar(respuesta)


# --- Cuenta del vendedor (OAuth) ---

def _url_vuelta() -> str:
    """Tiene que ser idéntica a la cargada en la aplicación de Mercado Pago."""
    return f"{os.environ['FRONTEND_URL']}/cobros"


def url_autorizacion(state: str) -> str:
    """Página de Mercado Pago donde el vendedor autoriza a CVD."""
    return "https://auth.mercadopago.com/authorization?" + urlencode({
        "client_id": os.environ["MP_QR_CLIENT_ID"], "response_type": "code", "platform_id": "mp",
        "state": state, "redirect_uri": _url_vuelta()
    })


def pedir_token(**datos) -> dict:
    """
    Cambia el código de autorización (code=...) o el refresh token (refresh_token=...) por un token del vendedor.
    """
    cuerpo = {"client_id": os.environ["MP_QR_CLIENT_ID"], "client_secret": os.environ["MP_QR_CLIENT_SECRET"], **datos}
    if "code" in datos:
        cuerpo |= {"grant_type": "authorization_code", "redirect_uri": _url_vuelta()}
    else:
        cuerpo["grant_type"] = "refresh_token"
    respuesta = httpx.post(f"{API_MP}/oauth/token", json=cuerpo, timeout=15)
    _verificar(respuesta)
    return respuesta.json()


def es_cuenta_de_prueba(token: str) -> bool:
    respuesta = httpx.get(f"{API_MP}/users/me", headers=_headers(token=token), timeout=15)
    _verificar(respuesta)
    return "test_user" in (respuesta.json().get("tags") or [])


def ubicar(provincia: str, localidad: str) -> dict | None:
    """Centro de la localidad según Georef (API oficial). None si no existe."""
    respuesta = httpx.get(f"{API_GEOREF}/localidades", timeout=15, params={
        "nombre": localidad, "provincia": provincia, "max": 1, "campos": "centroide"
    })
    _verificar(respuesta)
    encontradas = respuesta.json()["localidades"]
    return encontradas[0]["centroide"] if encontradas else None


def crear_caja(token: str, mp_user_id, provincia: str, localidad: str, centro: dict) -> str:
    """
    El QR presencial exige una sucursal y una caja en la cuenta del vendedor, y la sucursal se ve en el mapa
    de Mercado Pago. Por eso se carga el centro de la localidad y un nombre genérico, nunca su domicilio.
    """
    # Un id nuevo cada vez: si falla a mitad de camino, reintentar no choca con la sucursal anterior
    sucursal_id, caja_id = f"CVDS{uuid4().hex[:12]}", f"CVDC{uuid4().hex[:12]}"
    respuesta = httpx.post(f"{API_MP}/users/{mp_user_id}/stores", headers=_headers(token=token), timeout=15, json={
        "name": "CVD", "external_id": sucursal_id,
        "location": {
            "street_name": "Centro", "street_number": "0", "city_name": localidad,
            "state_name": "Capital Federal" if provincia == "CABA" else provincia,
            "latitude": centro["lat"], "longitude": centro["lon"], "reference": "Encuentro a coordinar"
        }
    })
    _verificar(respuesta)
    respuesta = httpx.post(f"{API_MP}/v2/pos", headers=_headers({"X-Idempotency-Key": caja_id}, token), timeout=15, json={
        "name": "CVD", "store_id": str(respuesta.json()["id"]), "external_id": caja_id,
        "config": {"qr": {"operating_mode": "pdv"}}
    })
    _verificar(respuesta)
    return caja_id


# --- QR presencial (API de Orders) ---

def crear_orden_qr(token: str, caja_id: str, transaccion_id: str, monto) -> tuple[str, str]:
    """
    Crea un QR de un solo pago en la cuenta del vendedor. Devuelve (id de la orden, texto del QR).
    """
    respuesta = httpx.post(f"{API_MP}/v1/orders", headers=_headers({"X-Idempotency-Key": str(uuid4())}, token), timeout=15, json={
        "type": "qr",
        "total_amount": f"{monto:.2f}",
        "description": "Articulo escolar",
        "external_reference": f"{transaccion_id}_{uuid4().hex[:8]}", # Único por orden: el vendedor puede generar otro QR
        "expiration_time": f"PT{MINUTOS_QR}M",
        "config": {"qr": {"external_pos_id": caja_id, "mode": "dynamic"}},
        "transactions": {"payments": [{"amount": f"{monto:.2f}"}]}
    })
    _verificar(respuesta)
    orden = respuesta.json()
    return orden["id"], orden["type_response"]["qr_data"]


def obtener_orden(token: str, orden_id: str) -> dict:
    respuesta = httpx.get(f"{API_MP}/v1/orders/{orden_id}", headers=_headers(token=token), timeout=15)
    _verificar(respuesta)
    return respuesta.json()


def cancelar_orden(token: str, orden_id: str) -> None:
    """Anula un QR que todavía no se pagó. Si se está pagando o ya se pagó, Mercado Pago lo rechaza."""
    respuesta = httpx.post(f"{API_MP}/v1/orders/{orden_id}/cancel", headers=_headers({"X-Idempotency-Key": f"anular-{orden_id}"}, token), timeout=15)
    _verificar(respuesta)


def firma_valida(x_signature: str, x_request_id: str, data_id: str, clave: str = "MP_WEBHOOK_SECRET") -> bool:
    """
    Verifica que el webhook lo mandó Mercado Pago (HMAC-SHA256 con la clave secreta de la aplicación).
    Formato del header: "ts=1700000000,v1=<hash hex>". Los id con letras se firman en minúsculas.
    """
    partes = dict(p.strip().split("=", 1) for p in (x_signature or "").split(",") if "=" in p)
    manifest = f"id:{(data_id or '').lower()};request-id:{x_request_id};ts:{partes.get('ts')};"
    secreto = os.getenv(clave)
    if not secreto:
        return False  # Sin clave configurada no hay forma de validar: se rechaza el aviso
    esperado = hmac.new(secreto.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, partes.get("v1", ""))
