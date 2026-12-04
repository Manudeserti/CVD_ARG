# 03 · Arquitectura y flujo de pago

> Borrador. Decisiones relacionadas: [001](../decisiones/001-stack-frontend.md), [003](../decisiones/003-backend-en-vercel.md), [004](../decisiones/004-comision-por-adelantado.md) (reemplaza a la [002](../decisiones/002-retencion-de-fondos.md)), [005](../decisiones/005-rediseno-de-la-comision.md) (cambia las reglas de la 004).

## Componentes

El diagrama de despliegue y componentes está en el [capítulo 07](07-diseno-del-sistema.md#diagrama-de-despliegue-y-componentes).

| Componente | Responsabilidad |
|---|---|
| Frontend | Interfaz responsive, dibujo de los códigos QR y escaneo del de entrega |
| Backend | Reglas de negocio, autenticación, máquina de estados, integración con Mercado Pago |
| Base de datos | Persistencia; RLS activo para cerrar el acceso directo por la API pública de Supabase |
| Mercado Pago | Cobro y devolución de la comisión, vinculación de la cuenta del vendedor y cobro del precio con QR |
| Georef | Ubicación de la localidad del vendedor, para la sucursal que exige Mercado Pago |
| Vercel Cron | Vencimiento diario de operaciones; mantiene activa la base |

## Flujo del dinero

| Pago | Cuándo | Quién cobra | Cómo |
|---|---|---|---|
| Comisión (5 %) | Dentro de las 24 horas de la reserva | La plataforma | Checkout Pro |
| Precio | En el encuentro, con el artículo a la vista | El vendedor, en su cuenta | Código QR de Mercado Pago, que genera la plataforma con autorización del vendedor, o efectivo |

El precio nunca pasa por la cuenta de la plataforma (R-07). Si se paga en efectivo, la plataforma solo registra que el vendedor escaneó el código de entrega del comprador. Para generar el código de cobro en la cuenta del vendedor hacen falta dos cosas: su autorización, que se pide una sola vez con OAuth, y una sucursal con una caja, que Mercado Pago exige para el QR presencial y que la plataforma crea al vincular la cuenta.

La plataforma usa dos aplicaciones de Mercado Pago: una para Checkout Pro y otra para el código QR. Cada una firma sus avisos con su propia clave.

## Diagramas de secuencia de la integración con Mercado Pago

Son diagramas de interacción de diseño, con la notación de Larman (2003, cap. 15). Los participantes son las piezas del software que colaboran en cada caso de uso:
- `:PantallaDeOperación` y `:PantallaDeCobros` son pantallas del frontend (`Transaccion.tsx` y `Cobros.tsx`). Son instancias, por eso van subrayadas.
- `transaccion_router`, `pago_router` y `cobro_router` reciben los pedidos.
- `pagos` es el módulo que habla con Mercado Pago y con Georef.
- `cuentas` es el módulo que guarda y lee la cuenta vinculada de cada vendedor.

Todos salvo las pantallas son módulos de Python sin clases, que se usan llamando a sus funciones. Larman (2003, fig. 15.27) dibuja los mensajes a una clase, y no a una instancia, con el nombre sin subrayar.

Los mensajes son las funciones reales del código. Las llamadas a Mercado Pago y a Georef, que son sistemas externos, se nombran por su intención. Los accesos a la base de datos no son mensajes entre objetos, así que figuran como notas.

Además:
- Las cajas de activación muestran quién tiene el control en cada momento.
- Los retornos van en línea punteada.
- Una condición entre corchetes indica que el mensaje se envía solo si se cumple.
- El asterisco marca una iteración.

Hay un diagrama por caso de uso, con su escenario principal. Se muestran los cuatro que concentran la integración con Mercado Pago. Los demás no involucran sistemas externos o repiten los mismos mensajes, y sus pasos están en el capítulo 06.

### CU-17 · Vincular la cuenta de Mercado Pago

![Diagrama de secuencia de CU-17 Vincular la cuenta de Mercado Pago](diagramas/secuencia-vincular.svg)

**Figura 3.1.** Diagrama de secuencia de CU-17 Vincular la cuenta de Mercado Pago. Fuente: elaboración propia.

El vendedor autoriza en el sitio de Mercado Pago, así que la plataforma nunca ve su contraseña. El `state` es un dato firmado que viaja con el vendedor y vuelve con él: dice quién empezó, para qué localidad y hasta cuándo vale. `terminar_vinculacion` lo verifica antes de seguir, para que nadie pueda vincular su cuenta en el usuario de otro. La localidad se consulta de nuevo al terminar porque el backend no guarda nada entre los dos pedidos.

### CU-08 · Pagar la comisión

![Diagrama de secuencia de CU-08 Pagar la comisión](diagramas/secuencia-pagar.svg)

**Figura 3.2.** Diagrama de secuencia de CU-08 Pagar la comisión. Fuente: elaboración propia.

Antes de crear la preferencia, `iniciar_pago` lee la operación y verifica que sea una venta pendiente del comprador que pide pagar. Cuando llega el aviso, `pago_router` no se fía de su contenido: verifica la firma y le consulta el pago a Mercado Pago (RNF-07).

El pago se confirma por dos caminos que no dependen entre sí:
- Mercado Pago le avisa al backend que recibió el pago (`webhook_mercadopago`).
- Mercado Pago lleva al comprador de vuelta a la pantalla de la operación (`volver`).

Como el aviso puede llegar después de que el comprador vuelve, la pantalla consulta las operaciones cada 5 segundos hasta ver la suya confirmada.

### CU-18 · Cobrar una venta con QR

![Diagrama de secuencia de CU-18 Cobrar una venta con QR](diagramas/secuencia-cobrar.svg)

**Figura 3.3.** Diagrama de secuencia de CU-18 Cobrar una venta con QR. Fuente: elaboración propia.

`generar_qr_de_cobro` bloquea la operación y verifica que quien pide sea el vendedor y que el comprador ya haya visto el contacto. Si ya hay un código vigente devuelve el mismo, para que nunca existan dos códigos que se puedan pagar por la misma venta.

El aviso dice de qué operación es, pero eso sirve solo para ubicarla. Lo que cierra la venta es la orden consultada a Mercado Pago: tiene que estar pagada, ser de esa operación y por el precio exacto (RN-20).

### CU-12 · Cancelar una operación

![Diagrama de secuencia de CU-12 Cancelar una operación](diagramas/secuencia-cancelar.svg)

**Figura 3.4.** Diagrama de secuencia de CU-12 Cancelar una operación, con sus dos acciones opcionales: anular el código de cobro y devolver la comisión. Fuente: elaboración propia.

Las dos acciones nunca ocurren en la misma cancelación: el código de cobro existe recién después de ver el contacto, y la devolución ocurre solo antes de verlo. Por eso cada mensaje lleva su condición.

`cancelar_transaccion` lee la operación con bloqueo de fila, para que una cancelación y un cobro simultáneos no se pisen. También verifica que el usuario sea parte de la operación y que esta siga en curso. Las dos llamadas a Mercado Pago se hacen antes de modificar la base. Los dos cambios en la base, el de la operación y el de la publicación, se confirman juntos al final.

## Decisiones de diseño del pago

- **El webhook no se cree a sí mismo.** Primero se verifica la firma HMAC-SHA256 (`x-signature`) con la clave secreta de la aplicación; después se consulta el pago o la orden a la API de Mercado Pago. El cuerpo del aviso nunca se usa como fuente de verdad.
- **Idempotencia.** Mercado Pago reintenta los avisos que no reciben un 200. Cada aviso modifica la base solo si la operación está en un estado que lo admite, así que recibirlo dos veces no tiene efecto.
- **Pago tardío o repetido.** Si llega un pago aprobado para una reserva ya cancelada, o un segundo pago de la misma comisión, se devuelve automáticamente (RN-27).
- **Devoluciones seguras de reintentar.** Cada devolución se envía con una clave de idempotencia; si se reintenta, Mercado Pago no devuelve dos veces.
- **Primero Mercado Pago, después la base.** Si Mercado Pago rechaza una devolución o no puede anular un código, la operación queda como estaba.
- **Una operación vencida por vez.** La tarea diaria cierra cada operación en su propia transacción. Si Mercado Pago rechaza una devolución, las demás se cierran igual y esa se reintenta al día siguiente.
- **Un solo código de cobro vigente.** Vale 15 minutos. Antes de generar otro se consulta si el anterior se pagó, por si el aviso no llegó.
- **La credencial del vendedor se renueva sola.** Dura 180 días y se renueva cuando le faltan 30, la primera vez que se usa. La nueva se guarda en una transacción propia, porque la anterior deja de servir aunque después falle la operación que la pidió.
- **Comisión sin efectivo.** La preferencia excluye los medios en efectivo, porque se acreditan después de las 24 horas que dura la reserva. La preferencia vence con ese mismo plazo.

## Plazos

| Plazo | Valor | Qué pasa al vencer |
|---|---|---|
| Pago de la comisión | 24 horas desde la reserva | La venta pasa a `cancelado` y el artículo vuelve al catálogo |
| Ver el contacto | 24 horas desde el pago de la comisión | La venta pasa a `arrepentido`, la comisión se devuelve y el artículo vuelve al catálogo |
| Encuentro (venta) | 7 días desde que se ve el contacto, más 7 si se extiende | La venta pasa a `vencido`, la comisión no se devuelve y el artículo queda en pausa |
| Encuentro (donación) | 4 días | Se cancela y el artículo vuelve al catálogo |
| Código de cobro | 15 minutos | El vendedor puede generar otro |
| Reclamar | 48 horas desde el vencimiento, la cancelación del vendedor o el aviso de que no fue | Ya no se puede reclamar |
| Responder un reclamo | 48 horas | Se devuelve la comisión |

Los vencimientos de las operaciones y de los reclamos se revisan una vez por día (R-03), así que pueden aplicarse hasta un día después, o más si hay un código de cobro reciente.

## Referencias

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.
