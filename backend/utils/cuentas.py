"""
Cuentas de Mercado Pago vinculadas por los vendedores.
Los tokens se guardan cifrados (pgcrypto) con CLAVE_CIFRADO: una copia de la base sola no alcanza para usarlos.
"""
import os
from datetime import datetime, timedelta, timezone

from database.database import get_db_connection, error_interno
from utils import pagos

DIAS_ANTES_DE_RENOVAR = 30 # El token dura 180 días


def _vencimiento(token: dict) -> datetime:
    return datetime.now(timezone.utc) + timedelta(seconds=int(token["expires_in"]))


def esta_vinculada(cursor, usuario_id) -> bool:
    cursor.execute("SELECT 1 FROM cuentas_mp WHERE usuario_id = %s;", (str(usuario_id),))
    return cursor.fetchone() is not None


def guardar(cursor, usuario_id, token: dict, caja_id: str) -> None:
    clave = os.environ["CLAVE_CIFRADO"]
    cursor.execute('''
        INSERT INTO cuentas_mp (usuario_id, access_token, refresh_token, token_vence, caja_id)
        VALUES (%s, pgp_sym_encrypt(%s, %s), pgp_sym_encrypt(%s, %s), %s, %s)
        ON CONFLICT (usuario_id) DO UPDATE SET
            access_token = EXCLUDED.access_token, refresh_token = EXCLUDED.refresh_token,
            token_vence = EXCLUDED.token_vence, caja_id = EXCLUDED.caja_id, fecha_vinculacion = now();
    ''', (str(usuario_id), token["access_token"], clave, token.get("refresh_token"), clave, _vencimiento(token), caja_id))


def obtener(usuario_id) -> tuple[str, str] | None:
    """
    Devuelve (token, caja) del vendedor, o None si no vinculó su cuenta.
    Renueva el token si está por vencer. Usa su propia conexión: el refresh token sirve una sola vez,
    así que el nuevo tiene que quedar guardado aunque después falle la operación que lo pidió.
    """
    clave = os.environ["CLAVE_CIFRADO"]
    conexion = get_db_connection()
    try:
        with conexion, conexion.cursor() as cursor:
            cursor.execute('''
                SELECT pgp_sym_decrypt(access_token, %s), pgp_sym_decrypt(refresh_token, %s), token_vence, caja_id
                FROM cuentas_mp WHERE usuario_id = %s FOR UPDATE;
            ''', (clave, clave, str(usuario_id)))
            cuenta = cursor.fetchone()
            if not cuenta:
                return None
            acceso, renovacion, vence, caja_id = cuenta

            if renovacion and vence < datetime.now(timezone.utc) + timedelta(days=DIAS_ANTES_DE_RENOVAR):
                try:
                    token = pagos.pedir_token(refresh_token=renovacion)
                except Exception:
                    error_interno("No se pudo renovar el token del vendedor") # Solo lo registra: el actual puede servir todavía
                else:
                    guardar(cursor, usuario_id, token, caja_id)
                    acceso = token["access_token"]
            return acceso, caja_id
    finally:
        conexion.close()
