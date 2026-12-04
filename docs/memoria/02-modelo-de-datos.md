# 02 · Modelo de datos y estados

> Borrador. El esquema completo está en [`backend/database/schema.sql`](../../backend/database/schema.sql) y los cambios sobre la base existente en `backend/database/migraciones/`.

## Modelo de datos

El modelo de datos usa el perfil UML de modelado de datos (Larman, 2003, cap. 34, fig. 34.2):
- Cada tabla es una clase con el estereotipo «Table».
- Cada columna figura con su tipo de PostgreSQL. Las claves primarias se marcan con «PK» y las ajenas con «FK».
- Las relaciones son asociaciones con multiplicidad. Un 1 del lado de la tabla referenciada indica que la clave ajena es obligatoria (`NOT NULL`), y un 0..1, que puede quedar vacía.
- Como en el libro, las claves ajenas obligatorias llevan además un rombo relleno del lado de la tabla referenciada. Ese rombo de agregación indica que no puede existir una fila sin su fila relacionada; por ejemplo, una transacción sin su publicación. No significa que se borre en cascada: las filas no se borran (las publicaciones se dan de baja con un estado).

![Modelo de datos](diagramas/modelo-de-datos.svg)

**Figura 2.1.** Modelo de datos de la plataforma. Fuente: elaboración propia.

Las columnas y los tipos son los de `schema.sql`. Las restricciones que no se ven en el diagrama son:
- `email` y `qr_token` son únicos.
- Los valores permitidos de `rol`, `categoria`, `tipo` y de cada `estado` se controlan con `CHECK`.
- Está la restricción `precio_segun_tipo`, que se explica más abajo.

Que una publicación tenga como máximo una solicitud de colegio (0..1) lo garantiza el código y no la base. La solicitud solo se crea al publicar. Si se rechaza, el dueño elige otro colegio de la lista y no se crea otra.

Que una operación tenga como máximo un reclamo, y un usuario como máximo una cuenta vinculada, lo garantiza la base: `reclamos.transaccion_id` es único y `cuentas_mp.usuario_id` es la clave primaria.

La tabla `transacciones_escrow` conserva el nombre que tenía cuando la plataforma retenía el pago. Cambiarlo no aporta nada al funcionamiento, así que se dejó.

Este modelo no es el modelo del dominio del capítulo 07: aquel muestra clases conceptuales del problema y este, cómo se guardan los datos.

Decisiones del modelo:

- **`vendedor_id` se repite en la transacción** aunque se podría obtener de la publicación. Así la transacción conserva quién vendió aunque la publicación cambie, y las consultas de historial no necesitan un JOIN.
- **`monto` y `comision_plataforma` se guardan en la transacción** (precio congelado): si el vendedor edita el precio después, la operación en curso no cambia.
- **`qr_token` es un UUID aleatorio** generado por la base. No se puede adivinar ni derivar de otros datos. Es el código de entrega de las donaciones y de las ventas en efectivo: la API solo se lo muestra a quien recibe el artículo.
- **`vence_el` guarda el plazo de cada operación** en lugar de calcularlo desde la fecha de creación. Así, extender el plazo es cambiar una fecha y vencer es una sola consulta.
- **`contacto_visto_en` es una fecha y no un estado más.** Dice si el comprador vio el contacto y deja registrado cuándo usó el servicio, que es lo que define si la comisión se puede devolver por arrepentimiento (capítulo 04).
- **La reputación no se guarda:** se cuenta al mostrar la publicación, así no puede quedar distinta de las operaciones.
- **`orden_id`, `orden_qr` y `orden_vence` guardan solo el último código de cobro.** Alcanza, porque antes de generar otro se verifica que el anterior no esté vigente ni pagado.
- **Los tokens de `cuentas_mp` se guardan cifrados** con pgcrypto, y la clave es una variable del servidor. Se evaluó guardarlos sin cifrar, porque la base ya es privada. Se descartó: con una copia de la base se podrían generar cobros en cuentas ajenas.
- **El reclamo es una tabla aparte** y no más columnas de la transacción, porque la mayoría de las operaciones no tiene ninguno.
- **Las publicaciones no se borran:** se marcan con estado `baja` para no perder el historial de transacciones que las referencian.
- **Los usuarios guardan sus intentos de login fallidos** (`intentos_fallidos`, `bloqueado_hasta`): después de 5 seguidos, la cuenta se bloquea 15 minutos. El bloqueo vive en la base y no en la memoria del servidor porque el backend corre como funciones sin estado compartido.

### Ventas y donaciones: una entidad con discriminador de tipo

El protocolo define dos tipos de publicación, ventas y donaciones, que conviven en el mismo catálogo. Se evaluaron dos formas de modelarlas:

1. **Una interfaz común y dos subtipos** (idea inicial del autor): una tabla `publicaciones` con los datos compartidos y dos tablas hijas, `ventas` y `donaciones`, o la herencia de tablas de PostgreSQL.
2. **Una sola entidad con un discriminador de tipo:** la tabla `publicaciones` con un campo `tipo` (`venta` o `donacion`) y una restricción de integridad que ata el precio al tipo.

Se eligió la segunda. Ventas y donaciones comparten todos los atributos salvo el precio, así que los subtipos no tendrían columnas propias: solo agregarían JOINs en cada consulta del catálogo, que es la operación más frecuente. La regla que diferencia a los dos tipos queda garantizada por la base de datos:

```sql
CONSTRAINT precio_segun_tipo CHECK (
    (tipo = 'venta' AND precio > 0) OR (tipo = 'donacion' AND precio = 0)
)
```

La API valida lo mismo para devolver mensajes claros, pero la restricción en la base asegura la regla aunque un dato llegue por otro camino. Las donaciones se devuelven con `precio: 0` y el frontend muestra "Donación" en lugar de un importe.

## Estados de una transacción

![Diagrama de estados de una operación](diagramas/estados-operacion.svg)

**Figura 2.2.** Diagrama de estados de una operación. Fuente: elaboración propia.

El diagrama sigue la notación de Larman (2003, cap. 29):
- Cada transición se rotula con el evento que la dispara.
- Entre corchetes va la condición de guarda, que tiene que cumplirse para que la transición ocurra.
- Después de la barra va la acción que se ejecuta al pasar de estado.

Los estados llevan el mismo nombre que el valor de `estado_pago` en la base, con una excepción: `ConfirmadoSinContacto` y `ConfirmadoConContacto` son los dos `confirmado`, y los distingue `contacto_visto_en`.

| Estado | Significado |
|---|---|
| `pendiente` | Venta reservada sin la comisión pagada, o donación sin entregar |
| `confirmado` | La comisión está pagada. Hasta que el comprador ve el contacto tiene 24 horas para arrepentirse; después corre el plazo del encuentro |
| `concretado` | Se pagó el precio con el código de cobro, o se escaneó el código de entrega (donación o venta en efectivo) |
| `cancelado` | Se cerró sin devolución: se canceló, venció sin pagar o se rechazó el reclamo |
| `arrepentido` | El comprador canceló antes de ver el contacto, o dejó pasar las 24 horas. La comisión se devolvió |
| `cancelo_vendedor` | El vendedor canceló después de que se vio el contacto. El comprador puede pedir la comisión |
| `reembolsado` | Se cerró y la comisión se devolvió por otro motivo |
| `vencido` | Pasó el plazo del encuentro |
| `no_vino` | El vendedor avisó que el comprador no fue |
| `en_reclamo` | El comprador reclamó y falta resolver |

- **Superestado `SinConcretar`:** agrupa los estados desde los que un precio pagado concreta la venta. El aviso del pago puede llegar cuando la operación ya se cerró por otro camino, y el pago prueba que la venta se hizo (RN-07). Los estados anidados evitan repetir la misma flecha (Larman, 2003, fig. 29.5).
- **Superestado `Reclamable`:** agrupa los estados desde los que el comprador puede abrir un reclamo. La guarda `[en plazo]` es la de RN-23. `CancelóVendedor` queda afuera porque ahí reclamar devuelve la comisión en el momento.
- **`cancelar` depende de si ya se vio el contacto** (RN-08). Antes, se devuelve la comisión, cancele quien cancele. Después, el comprador la pierde, y si cancela el vendedor la operación pasa a `CancelóVendedor`.
- **`Arrepentido` es un estado aparte de `Reembolsado`** para reconocer a quien no puede volver a reservar ese artículo (RN-28).
- **`vencerPlazo`** es un evento de tiempo. Lo detecta el Planificador de tareas (CU-14). Desde `EnReclamo`, es el plazo de 48 horas del vendedor para responder.
- **`comisiónPagada [sin pago anterior]` desde `Cancelado`** es el pago tardío: el comprador paga una reserva que ya se canceló, y el sistema se lo devuelve (RN-27).
- **Desde `Reembolsado` y `Arrepentido` no sale ninguna flecha:** si la comisión ya se devolvió, un pago del precio no cambia la operación, porque la comisión no se puede volver a cobrar.

Larman (2003, cap. 29) aclara que no hace falta dibujar todos los eventos posibles. Por eso no figuran los que no cambian el estado, como generar un código de cobro o negar un reclamo.

## Estados de una publicación

| Estado | Significado | Aparece en el catálogo |
|---|---|---|
| `disponible` | Se puede comprar o solicitar | Sí |
| `reservado` | Tiene una operación en curso | No |
| `vendido` | Se concretó la venta o se entregó la donación | No |
| `pausada` | Venció su venta o hubo un reclamo, y el dueño decide si la vuelve a publicar | No |
| `baja` | El dueño la retiró | No |
| `pendiente_colegio` | Espera que se resuelva el alta de su colegio | No |
| `borrador` | El alta del colegio se rechazó y el dueño tiene que elegir otro | No |

El diagrama de estados de la publicación está en el capítulo 07 (figura 7.4).

## Concurrencia

Las operaciones que leen un estado y después lo cambian (reservar, ver el contacto, cobrar, escanear, cancelar, extender, reclamar, vencer y dar de baja) bloquean la fila con `SELECT ... FOR UPDATE` dentro de la misma transacción. Si dos compradores intentan reservar el mismo artículo a la vez, el segundo espera a que termine el primero y después encuentra el artículo `reservado`. Lo mismo evita que una cancelación y un cobro simultáneos dejen la operación en un estado inconsistente.

Con el código de cobro no alcanza el bloqueo de fila, porque el pago ocurre fuera del sistema. Por eso, antes de cerrar la operación por otro camino, el código se anula en Mercado Pago (RN-26).

## Referencias

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.
