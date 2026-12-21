# 05 · Diseño de la interfaz

> Borrador. Decisiones relacionadas: [001](../decisiones/001-stack-frontend.md), [004](../decisiones/004-comision-por-adelantado.md), [005](../decisiones/005-rediseno-de-la-comision.md). Faltan las capturas de los bocetos y de las pantallas terminadas.

La interfaz se diseña primero para celular, porque el cobro y la entrega ocurren en el encuentro presencial. La navegación principal es una barra inferior con cuatro íconos: Catálogo, Publicar, Mis artículos y Operaciones; cada nombre es el título de su sección.

La primera visita muestra una bienvenida: el lema, cómo funciona en tres pasos y la elección de la ubicación, que queda guardada en el navegador para filtrar el catálogo. Desde ahí se puede seguir de tres formas: ver los artículos sin cuenta, registrarse o ingresar. La cuenta se arma en la misma pantalla, con dos pestañas (Ingresar y Crear cuenta), y al terminar lleva al catálogo con la ubicación elegida. Registrarse e ingresar se sumaron a la bienvenida porque el lema dice "Comprá. Vendé. Doná.", pero solo el camino de quien busca estaba armado: quien venía a vender o donar tenía que ir al catálogo y tocar Publicar para que recién ahí se le pidiera la cuenta.

Las visitas siguientes y los enlaces directos a un artículo no pasan por la bienvenida. Fuera de ella, el ingreso se sigue pidiendo recién al reservar, publicar o entrar a una sección privada, y al terminar se vuelve a lo que se estaba haciendo. Ver los artículos nunca requiere cuenta (RN-16).

El cambio entre el buscador y la cuenta se anima pieza por pieza: primero sale cada elemento de uno y después entra cada elemento del otro, en menos de un segundo. Si el sistema tiene activada la opción de reducir el movimiento, el cambio es directo. Las pestañas también se recorren con las flechas del teclado.

El estilo surgió de comparar cuatro direcciones visuales: fondo de hoja cuadriculada, títulos manuscritos (Caveat), azul marino y naranja como colores principales, y tarjetas con bordes suaves.

## Mapa de navegación

La navegación se modela con un diagrama de estados, como propone Larman (2003, cap. 29) para las ventanas de una aplicación:
- Cada pantalla es un estado.
- Cada acción del usuario es una transición, con su condición de guarda entre corchetes cuando la tiene.

![Diagrama de estados de la navegación](diagramas/navegacion.svg)

**Figura 5.1.** Diagrama de estados de la navegación. Fuente: elaboración propia.

- **Superestado `Bienvenida`:** contiene el `Buscador` y la `Cuenta`, que también es un superestado, con una pestaña por subestado. Siguen la notación de estados anidados de Larman (2003, fig. 29.5):
  - El pseudo-estado inicial de cada superestado marca el subestado con el que empieza.
  - `volverAlInicio` sale del borde de `Cuenta`, así que vale desde las dos pestañas.
  - La transición hacia el catálogo tiene dos eventos, `ingresar, crearCuenta`, uno por pestaña.
- **Superestado `ConMenu`:** agrupa las pantallas que muestran el menú. Las cuatro opciones del menú (`irACatálogo`, `irAPublicar`, `irAMisArtículos` e `irAOperaciones`) salen del borde del superestado, así que valen desde cualquiera de esas pantallas.
- **`pedirIngreso [sin sesión]`:** ocurre al tocar "Ingresar" o al intentar algo que requiere cuenta, como publicar, reservar o ver las operaciones.
- **`ingresar` y `crearCuenta` desde `Ingresar` o `Registro`** llegan al borde de `ConMenu`: como dice la nota, la aplicación vuelve a la pantalla en la que estaba el usuario. Desde la bienvenida, en cambio, se sigue al catálogo.
- **Las dos guardas del estado inicial** eligen la primera pantalla: la bienvenida solo aparece en la primera visita.
- **`MercadoPago` y `Escanear`** quedan fuera del menú: el primero es el sitio externo, al que se va a pagar la comisión o a autorizar la cuenta, y el segundo ocupa toda la pantalla con la cámara.
- **`Cobros`** es donde el vendedor vincula su cuenta. Se llega desde sus artículos, o desde la publicación de una venta si todavía no la vinculó. Es opcional.

| Ruta | Función | Requerimientos | Sesión |
|---|---|---|---|
| `/bienvenida` | Presentación, ubicación y cuenta (`?cuenta=ingresar` o `?cuenta=crear`), solo la primera vez | RF-01 | No |
| `/` | Catálogo con filtros en cascada y carga por bloques | RF-03 | No |
| `/publicaciones/:id` | Detalle, reputación del vendedor y reserva | RF-05, RF-20 | Solo para reservar |
| `/ingresar`, `/registro` | Cuenta, cuando una acción la pide | RF-01 | No |
| `/publicar` | Alta con fotos | RF-02 | Sí |
| `/mis-publicaciones` | Ver, dar de baja y volver a publicar | RF-04, RF-19 | Sí |
| `/cobros` | Vincular la cuenta de Mercado Pago | RF-14 | Sí |
| `/transacciones` | Historial | RF-11 | Sí |
| `/transacciones/:id` | Pagar la comisión, ver el contacto o arrepentirse, códigos QR, extender, avisar que no vino, cancelar y reclamar | RF-06 a RF-09, RF-15 a RF-18 | Sí |
| `/escanear` | Cámara de quien entrega: el donante o el vendedor que cobra en efectivo | RF-07 | Sí |
| `/cuenta` | Modificar los datos, cambiar la contraseña y borrar la cuenta | RF-22 | Sí |
| `/privacidad` | Política de privacidad | RF-01 | No |
| `/arrepentimiento` | Botón de arrepentimiento | RF-23 | No |
| `/ayuda` | Cómo comprar, vender y donar, y preguntas frecuentes | — | No |
| `/admin/solicitudes` | Resolver el alta de colegios | RF-13 | Administrador |
| `/admin/reclamos` | Resolver los reclamos y atender los pedidos de arrepentimiento | RF-18, RF-23 | Administrador |
| `/admin/registro` | Registro de las acciones de los administradores | RF-21 | Administrador |

## Qué muestra una operación según su estado

| Estado | Comprador o receptor | Vendedor o donante |
|---|---|---|
| Venta `pendiente` | Aviso de la comisión, pagar, cancelar | Espera del pago, cancelar |
| Venta `confirmado`, sin ver el contacto | Aviso y botón para verlo, plazo, arrepentirse con devolución | Espera, cancelar con devolución |
| Venta `confirmado`, con el contacto visto | Contacto, plazo y extensión, qué hacer en el encuentro, código de entrega, reclamar, cancelar sin devolución | Contacto, plazo y extensión, generar el código de cobro, escanear el de entrega, avisar que no vino, cancelar |
| Donación `pendiente` | Código de entrega, contacto, cancelar | Escanear, contacto, cancelar |
| `concretado` | Operación concretada, contacto | Operación concretada, contacto |
| `vencido`, `no_vino`, `cancelo_vendedor` | Informativo; reclamar, hasta 48 horas después | Solo informativo |
| `en_reclamo` | El reclamo con su foto, la respuesta y el contacto | El reclamo, responder y el contacto |
| `cancelado`, `arrepentido`, `reembolsado` | Solo informativo, con el reclamo si lo hubo | Solo informativo, con el reclamo si lo hubo |

Cada código se muestra únicamente a quien corresponde y mientras sirve: el de cobro al vendedor (RN-19) y el de entrega a quien recibe el artículo (RN-04, RN-06). Toda acción que no se puede deshacer pide una confirmación que dice qué pasa con la comisión.

## Referencias

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.
