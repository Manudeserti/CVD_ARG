import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from routers import institucion_router
from routers import usuario_router
from routers import publicacion_router
from routers import transaccion_router
from routers import pago_router
from routers import cobro_router
from routers import reclamo_router
from routers import admin_router
from routers import arrepentimiento_router

# Inicializamos la API
app = FastAPI(
    title="API - Plataforma Escolar",
    description="Backend transaccional para compra/venta de uniformes",
    version="1.0.0"
)

# El navegador le habla a la API a través del dominio del frontend (reescritura de /api en Vercel y proxy de Vite en local),
# así que no hace falta CORS. Como la sesión viaja en una cookie, además de SameSite se rechaza todo pedido que modifique
# datos si lo dispara una página de otro origen. Mercado Pago y Vercel Cron no mandan Origin y no se ven afectados.
ORIGENES = {"http://localhost:5173"}
if os.getenv("FRONTEND_URL"):
    ORIGENES.add(os.environ["FRONTEND_URL"].rstrip("/"))


@app.middleware("http")
async def solo_desde_el_frontend(request: Request, call_next):
    origen = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origen and origen not in ORIGENES:
        return JSONResponse(status_code=403, content={"detail": "Pedido rechazado: no viene de la plataforma."})
    return await call_next(request)

# Conectamos los routers modulares a la aplicación principal
app.include_router(institucion_router.router)
app.include_router(usuario_router.router)
app.include_router(publicacion_router.router)
app.include_router(transaccion_router.router)
app.include_router(pago_router.router)
app.include_router(cobro_router.router)
app.include_router(reclamo_router.router)
app.include_router(admin_router.router)
app.include_router(arrepentimiento_router.router)
# Endpoint 1: Health Check
@app.get("/", tags=["Estado"])
def read_root():
    return {"status": "ok", "message": "Servidor FastAPI funcionando con arquitectura modular."}