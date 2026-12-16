# 006 · Sesión en una cookie httpOnly

**Fecha:** 16/12/2026 · **Estado:** Definida por el autor · probada en una base local · **publicada**

> Cambia cómo viaja la sesión, que se había definido en el Sprint A. El token JWT, su firma y su vencimiento de 2 horas no cambian (RNF-02).

## Contexto

El frontend guardaba el token de sesión en el almacenamiento local del navegador (`localStorage`) y lo mandaba en el encabezado `Authorization`. Cualquier código que llegue a ejecutarse en la página puede leer ese almacenamiento, así que un ataque de inyección de código (XSS) podría robar el token y usarlo desde otro lado durante 2 horas.

Una cookie marcada como httpOnly no se puede leer desde JavaScript: el navegador la guarda y la manda sola. El problema era el dominio:

- El frontend está en `cvd-arg-frontend.vercel.app` y el backend en `cvd-arg.vercel.app`. `vercel.app` figura en la lista pública de sufijos (*Public Suffix List*), así que los navegadores tratan cada subdominio como un sitio distinto.
- Una cookie que pone el backend mientras el usuario está en el frontend es, para el navegador, una cookie de terceros.
- Safari bloquea las cookies de terceros por defecto, también en Chrome para iPhone, que usa su motor. En un iPhone la sesión no se mantendría.

## Alternativas

| Opción | Ventajas | Desventajas |
|---|---|---|
| Seguir con `localStorage` | No cambia nada. No hace falta protección contra pedidos falsificados | Un script inyectado puede robar el token |
| Cookie del backend, entre sitios (`SameSite=None`) | Solo cambia el backend | No funciona en Safari ni en iPhone |
| Dominio propio para los dos (`cvd.com.ar` y `api.cvd.com.ar`) | Cookie del mismo sitio | Hay que comprar el dominio |
| **Reenviar `/api` desde el dominio del frontend** | Cookie del mismo sitio, sin costo. No hace falta CORS | Un salto más por pedido, dentro de Vercel |

## Decisión

El navegador le habla a la API en el dominio del frontend. Una regla de `frontend/vercel.json` reenvía `/api/...` al backend, y en desarrollo lo hace el proxy de Vite.

- El inicio de sesión guarda el JWT en la cookie `sesion`: `HttpOnly`, `Secure`, `SameSite=Lax`, ruta `/api` y 2 horas de duración. El token ya no va en el cuerpo de la respuesta.
- `POST /api/usuarios/logout` borra la cookie, porque JavaScript no puede hacerlo.
- El frontend solo guarda los datos para mostrar (nombre y rol). Al abrir la página con la versión nueva se borra la sesión vieja que guardaba el token.
- Como el navegador manda la cookie solo, hay que impedir que otra página dispare pedidos con ella (CSRF). `SameSite=Lax` impide que la mande en pedidos que modifican datos desde otro sitio, y además el backend rechaza con 403 todo pedido que modifique datos si su encabezado `Origin` no es el del frontend.
- Se quitó CORS: el navegador ya no llama al backend desde otro origen.
- Mercado Pago (webhooks) y Vercel Cron llaman al backend directo, sin cookie. El cron sigue autenticado con `CRON_SECRET`.

## Consecuencias

- Un script inyectado en la página ya no puede leer el token.
- Las pantallas de vista previa de Vercel no pueden operar: su origen no es `FRONTEND_URL` y su regla de reenvío apunta al backend de producción. Ya pasaba con CORS.
- Las pruebas de la API mandan la cookie en el encabezado `Cookie`. Se agregó `test_la_sesion_viaja_en_una_cookie_protegida` y la prueba del navegador verifica que el token no se pueda leer desde la página.
- La primera regla de reenvío (`/api/:path*`) no tomaba las rutas con barra final, como `/api/publicaciones/`, y el sitio publicado devolvió la página en lugar de la API durante alrededor de una hora del 16/12. Se cambió por `/api/:path(.*)`. El proxy de Vite sí las reenvía, por eso las pruebas locales no lo detectaron; el manual técnico agrega una verificación después de cada despliegue.
- La variable `VITE_API_URL` del proyecto del frontend en Vercel queda sin uso.
- Falta probar el inicio de sesión en un iPhone real.
