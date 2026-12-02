"""
Prueba del QR de cobro contra Mercado Pago, con todo lo demás en esta computadora.
Uso, desde backend:  venv/Scripts/python.exe prueba_qr/prueba.py [--real] [--limpiar]
  --real     cobra $ 100 de verdad, con MP_QR_ACCESS_TOKEN_REAL. Sin esto usa cuentas de prueba.
  --limpiar  solo borra las sucursales de CVD que hayan quedado en la cuenta.
Las claves van en prueba_qr/.env (git lo ignora). Nunca usa backend/.env, que apunta a la base publicada.
"""
import hashlib
import hmac
import os
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from dotenv import dotenv_values  # noqa: E402

SERVIDOR = "postgresql://postgres:test@localhost:5433/"
API, WEB = "http://localhost:8001", "http://localhost:5173"
REAL = "--real" in sys.argv
PRECIO, COMISION = (100, 5) if REAL else (1000, 50)
NOMBRE_CLAVE = "MP_QR_ACCESS_TOKEN_REAL" if REAL else "MP_QR_ACCESS_TOKEN"
token = (dotenv_values(Path(__file__).with_name(".env")).get(NOMBRE_CLAVE) or "").strip()
if not token:
    sys.exit(f"Falta {NOMBRE_CLAVE} en backend/prueba_qr/.env")

# Todo lo que está en backend/.env se pisa acá: load_dotenv no cambia lo que ya está definido
os.environ.update({
    "DATABASE_URL": SERVIDOR + "cvd_qr", "SECRET_KEY": "clave-solo-para-la-prueba-de-32-bytes-o-mas",
    "CLAVE_CIFRADO": "clave-solo-para-la-prueba", "CRON_SECRET": "x", "FRONTEND_URL": WEB, "BACKEND_URL": API,
    "MP_ACCESS_TOKEN": "x", "MP_WEBHOOK_SECRET": "x", "SUPABASE_URL": "https://prueba.invalid", "SUPABASE_SERVICE_KEY": "x",
    "MP_QR_CLIENT_ID": "", "MP_QR_CLIENT_SECRET": "x", "MP_QR_WEBHOOK_SECRET": "solo-para-la-prueba", "MP_QR_PRUEBA": "1",
})

import httpx  # noqa: E402
import psycopg2  # noqa: E402
from utils import cuentas, pagos  # noqa: E402
from utils.security import hash_password  # noqa: E402


def preparar_base():
    servidor = psycopg2.connect(SERVIDOR + "postgres")
    servidor.autocommit = True
    servidor.cursor().execute("DROP DATABASE IF EXISTS cvd_qr WITH (FORCE)")
    servidor.cursor().execute("CREATE DATABASE cvd_qr")
    servidor.close()


def pedir(metodo, ruta):
    r = httpx.request(metodo, pagos.API_MP + ruta, headers=pagos._headers(token=token), timeout=15)
    if r.is_error:
        raise RuntimeError(f"{metodo} {ruta}: {r.status_code} {r.text[:200]}")
    return r.json() if r.content else {}


def identificar():
    """Corta si la clave no es del ambiente pedido: en prueba no se cobra plata real, y al revés."""
    yo = pedir("GET", "/users/me")
    if ("test_user" in (yo.get("tags") or [])) == REAL:
        sys.exit("La clave es de una cuenta de prueba." if REAL else "La clave no es de una cuenta de prueba. No sigo, para no generar cobros reales.")
    return yo["id"]


def limpiar(usuario_mp):
    """Borra las sucursales que crea CVD (se reconocen por el external_id) y sus cajas. No toca otras."""
    for sucursal in pedir("GET", f"/users/{usuario_mp}/stores/search?limit=50").get("results", []):
        if sucursal.get("name") != "CVD" or not str(sucursal.get("external_id", "")).startswith("CVDS"):
            continue
        for caja in pedir("GET", f"/pos?store_id={sucursal['id']}").get("results", []):
            pedir("DELETE", f"/pos/{caja['id']}")
        pedir("DELETE", f"/users/{usuario_mp}/stores/{sucursal['id']}")
        print(f"OK  se borró la sucursal {sucursal['external_id']}")


def cargar_datos(conexion, caja):
    with conexion, conexion.cursor() as k:
        k.execute((BACKEND / "database" / "schema.sql").read_text(encoding="utf8"))
        ids = []
        for nombre in ("vendedor", "comprador"):
            k.execute("INSERT INTO usuarios (email, nombre, apellido, telefono, password_hash) VALUES (%s, %s, 'De Prueba', '2235550100', %s) RETURNING id",
                      (f"{nombre}@test.com", nombre.capitalize(), hash_password("clave-prueba-123")))
            ids.append(k.fetchone()[0])
        k.execute("INSERT INTO publicaciones (vendedor_id, titulo, categoria, tipo, precio, estado) VALUES (%s, 'Buzo de prueba', 'indumentaria', 'venta', %s, 'reservado') RETURNING id", (ids[0], PRECIO))
        k.execute('''INSERT INTO transacciones_escrow (publicacion_id, comprador_id, vendedor_id, monto, comision_plataforma, id_pago_externo, estado_pago, vence_el)
                     VALUES (%s, %s, %s, %s, %s, 'prueba', 'confirmado', now() + interval '7 days') RETURNING id''', (k.fetchone()[0], ids[1], ids[0], PRECIO, COMISION))
        operacion = k.fetchone()[0]
        cuentas.guardar(k, ids[0], {"access_token": token, "expires_in": 180 * 86400}, caja)
    return operacion


def avisar(orden):
    """Hace de Mercado Pago, que no puede avisarle a esta computadora: mismo aviso y misma firma."""
    ts, pedido = str(int(time.time())), uuid4().hex
    firma = hmac.new(os.environ["MP_QR_WEBHOOK_SECRET"].encode(), f"id:{orden['id'].lower()};request-id:{pedido};ts:{ts};".encode(), hashlib.sha256).hexdigest()
    return httpx.post(f"{API}/api/pagos/webhook-qr", params={"data.id": orden["id"], "type": "order"}, timeout=30,
                      headers={"x-signature": f"ts={ts},v1={firma}", "x-request-id": pedido},
                      json={"data": {"id": orden["id"], "external_reference": orden["external_reference"]}})


def seguir(conexion, operacion):
    visto = None
    while True:
        with conexion, conexion.cursor() as k:
            k.execute("SELECT orden_id, estado_pago FROM transacciones_escrow WHERE id = %s", (operacion,))
            orden_id, estado = k.fetchone()
        if estado == "concretado":
            return print("OK  la venta quedó cerrada. PRUEBA SUPERADA (Ctrl+C para salir)")
        if orden_id:
            try:
                orden = pagos.obtener_orden(token, orden_id)
            except Exception as e:
                print("No se pudo consultar la orden, reintento:", str(e)[:200])
            else:
                if (orden_id, orden["status"]) != visto:
                    visto = (orden_id, orden["status"])
                    print(f"Orden {orden_id}: {orden['status']} ({orden.get('status_detail')}), total {orden.get('total_amount')}")
                if orden["status"] == "processed":
                    r = avisar(orden)
                    print("Aviso de pago:", r.status_code, r.text)
        time.sleep(3)


usuario_mp = identificar()
if "--limpiar" in sys.argv:
    limpiar(usuario_mp)
    sys.exit()
preparar_base()
caja = pagos.crear_caja(token, usuario_mp, "Buenos Aires", "Mar del Plata", pagos.ubicar("Buenos Aires", "Mar del Plata"))
print("OK  Mercado Pago creó la sucursal y la caja")
conexion = psycopg2.connect(os.environ["DATABASE_URL"])
operacion = cargar_datos(conexion, caja)
procesos = [subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", "8001", "--log-level", "warning"], cwd=BACKEND)]
procesos.append(subprocess.Popen("npx vite --port 5173 --strictPort", cwd=BACKEND.parent / "frontend", shell=True,
                                 env={**os.environ, "VITE_API_URL": API}, stdout=subprocess.DEVNULL))
print(f"\n{'COBRO REAL' if REAL else 'Prueba'} de $ {PRECIO}. Entrá a {WEB}/transacciones/{operacion}\n  vendedor@test.com  /  clave-prueba-123\nGenerá el código de cobro y escanealo con el celular.\n")
try:
    seguir(conexion, operacion)
    limpiar(usuario_mp)
    procesos[0].wait()
except KeyboardInterrupt:
    pass
finally:
    for p in procesos:
        # En Windows, vite queda colgado de npx: hay que cerrar el árbol entero
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
