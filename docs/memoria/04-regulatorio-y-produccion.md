# 04 · Consideraciones regulatorias y camino a producción

> Borrador. Decisiones relacionadas: [002](../decisiones/002-retencion-de-fondos.md), [003](../decisiones/003-backend-en-vercel.md), [004](../decisiones/004-comision-por-adelantado.md), [005](../decisiones/005-rediseno-de-la-comision.md).

## Marco regulatorio

El protocolo proponía retener el dinero del comprador hasta confirmar la entrega. Si la plataforma cobra en su propia cuenta y después le paga al vendedor, custodia fondos de terceros. En Argentina eso puede encuadrar en:

| Ámbito | Norma | Qué exige |
|---|---|---|
| BCRA | Registro de Proveedores de Servicios de Pago (Com. "A" 6859 y modificatorias) | Inscripción para operar; los fondos de clientes deben estar disponibles en todo momento, en cuentas a la vista en bancos del país |
| UIF | Ley 27.739 y Resolución UIF 200/2024 | Los proveedores de servicios de cobros y pagos son sujetos obligados: identificación de clientes, oficial de cumplimiento, reportes de operaciones sospechosas |
| Impuestos | ARCA, Ingresos Brutos | Posibles regímenes de retención sobre las comisiones y los cobros |
| Consumidor | Ley 24.240 | Responsabilidad como intermediario en la operación |

Es un relevamiento general, no asesoramiento legal.

Por estas exigencias, el 02/12/2026 se reemplazó la retención (decisión 004). La plataforma cobra solo su comisión, que es dinero propio, y el precio va directo del comprador al vendedor. Así queda fuera la custodia de fondos de terceros, que es de donde salen los puntos del BCRA y de la UIF de la tabla; hay que confirmarlo con una consulta legal. Los de impuestos y consumidor siguen vigentes.

El cambio tiene un costo: el comprador pierde la protección de la retención. A cambio, paga el precio recién con el artículo a la vista.

El prototipo no opera con público real (R-02).

### Derecho de arrepentimiento

La plataforma le cobra al comprador un servicio contratado por internet. La Ley 24.240 (art. 34) y el Código Civil y Comercial (art. 1110) le dan 10 días para arrepentirse, sin que pueda renunciar a ese derecho. La Disposición 954/2025 aclara, en su artículo 3 b), que el botón de arrepentimiento no rige si el consumidor "efectivamente haya utilizado o consumido" el servicio.

La decisión 005 se apoya en esa excepción. El servicio se usa cuando el comprador toca "Ver contacto":
- **Antes de tocarlo**, puede arrepentirse sin dar motivos y se le devuelve todo. Si no hace nada en 24 horas, se le devuelve igual.
- **Después de tocarlo**, no se devuelve por arrepentirse. La aplicación se lo avisa antes.

Quedan dudas que tiene que resolver un abogado: la excepción está en una disposición, que vale menos que la ley, y no dice qué pasa con un servicio que empezó y no terminó. La decisión 005 tiene el detalle y las fuentes.

## Qué hace Mercado Pago con el dinero

Depende del medio de cobro.

**Checkout Pro (la comisión).** Al consultar los pagos de prueba a la API se observó que Mercado Pago no le acredita el dinero en el momento a quien cobra: el pago queda aprobado, pero con `money_release_status: pending` y una fecha de liberación unos 18 días posterior. Es decir, Mercado Pago ya aplica su propia retención antes de que el dinero esté disponible.

El plazo de liberación depende de la configuración de la cuenta y del medio de pago; el valor observado corresponde a las cuentas de prueba usadas. Como las operaciones terminan antes de esos 18 días (7 días, o 14 si se extiende el plazo, más 2 como máximo antes de ver el contacto), casi todas las devoluciones de la comisión ocurren mientras Mercado Pago todavía la retiene.

**Código QR (el precio).** En el cobro real del 02/12/2026 la liberación fue inmediata: `money_release_date` coincidió con `date_approved`. El vendedor puede comprobar el pago antes de entregar el artículo.

Mercado Pago le descuenta al vendedor. En dos cobros reales de $ 100 se acreditaron:

| Medio usado por el comprador | Acreditado | Retención de Ingresos Brutos | Cargo de Mercado Pago |
|---|---|---|---|
| Dinero en cuenta | $ 96,03 | $ 3,00 | $ 0,97 |
| Tarjeta de crédito | $ 89,39 | $ 3,00 | $ 7,61 |

La retención es la de SIRTAC para una cuenta no inscripta en Buenos Aires. No se encontró cómo excluir la tarjeta de crédito al crear el código. La aplicación se lo avisa al vendedor cuando publica.

**Efectivo (el precio).** El vendedor recibe el precio completo. Como la comisión ya está cobrada, a la plataforma no le cambia. A cambio, no queda más comprobante que el escaneo del código de entrega.

## Pruebas contra Mercado Pago

### Entorno de pruebas (2 y 3 de noviembre de 2026)

Estas pruebas son del circuito anterior, con el pago retenido. Se conservan porque la comisión usa las mismas llamadas a Mercado Pago (Checkout Pro, webhook y devolución). Los estados `retenido` y `liberado` ya no existen.

Con el backend desplegado en Vercel, usuarios de la plataforma de prueba y cuentas de prueba de Mercado Pago:

| Paso | Resultado |
|---|---|
| Crear el link de pago (preferencia de Checkout Pro) | Correcto |
| Pagar con la cuenta compradora de prueba | Correcto |
| Webhook firmado: la operación pasa a `retenido` con el id del pago | Correcto |
| Webhook sin firma | Rechazado (401) |
| Contacto de la contraparte después del pago | Correcto |
| El comprador intenta escanear su propio QR | Rechazado (403) |
| El vendedor escanea el QR: la operación pasa a `liberado` y el artículo a `vendido` | Correcto |
| Cancelar después del escaneo | Rechazado (400) |
| **Cancelar una operación pagada (devolución)** | **Rechazado por Mercado Pago** |

Mercado Pago rechazó todas las devoluciones con:

```
401 · Unauthorized use of live credentials
```

Se descartaron, una por una, estas causas:

| Variante | Resultado |
|---|---|
| Pago con saldo de la cuenta compradora de prueba | 401 |
| Pago con tarjeta de prueba, con sesión de la cuenta compradora | 401 |
| Pago con tarjeta de prueba como invitado, sin cuenta de prueba | 401 |
| Credenciales de prueba de la aplicación | 401 |
| Credenciales de producción de la cuenta vendedora de prueba | 401 |
| Saldo disponible cargado en la cuenta vendedora | 401 |
| Pedido de devolución varios minutos después del pago | 401 (el error es de permisos, no de tiempos) |

La documentación oficial, consultada también con el servidor MCP de Mercado Pago, no menciona este error para devoluciones. Conclusión: con Checkout Pro y cuentas de prueba, el entorno de pruebas no permite probar devoluciones.

En los tres casos rechazados, el backend respondió error (502) y no modificó la base: la operación siguió `retenido` y el artículo reservado. Es el comportamiento buscado con la regla "primero Mercado Pago, después la base" (capítulo 03): el sistema nunca registra una devolución que no ocurrió.

### Verificación con dinero real (3 de noviembre de 2026)

Para comprobar que el problema era del entorno de pruebas y no del código, se hizo una única operación real, fuera del backend desplegado:

1. Con las credenciales de producción de la cuenta del autor se creó un link de pago por $100.
2. Pagó otra persona, con su propia cuenta.
3. Se pidió la devolución con la misma llamada que usa el backend (`POST /v1/payments/{id}/refunds` con clave de idempotencia).

Mercado Pago respondió `201`, devolución aprobada por $100, y el pago quedó en estado `refunded`. La llamada de devolución del backend funciona contra Mercado Pago real.

Fue una excepción controlada: dinero propio, entre personas conocidas, devuelto en el acto y sin pasar por la plataforma.

### Comisión y cobro con QR (2 de diciembre de 2026)

| Prueba | Resultado |
|---|---|
| Comisión con cuentas de prueba, en la página publicada | Pagada; no ofrece Rapipago ni Pago Fácil |
| QR de $ 1.000 con cuentas de prueba, desde la computadora del autor | Pagado; la venta se cerró |
| QR de $ 100 reales, desde la computadora del autor | Pagado; la venta se cerró |
| Página publicada: vincular una cuenta real, cobrar $ 100 reales y recibir el aviso | Pagado; la venta se cerró sola |
| Página publicada: QR con un vendedor de prueba vinculado | Mercado Pago no creó la orden (`merchant_order_creation_error`) |

La causa de la última falla no está confirmada. Se sospecha de combinar una aplicación de una cuenta real con un vendedor de prueba. Por eso el cobro completo se verificó con dinero real: $ 100, entre personas conocidas. Al terminar se borraron la cuenta vinculada y la sucursal, y la página publicada volvió a aceptar solo cuentas de prueba.

### Cobertura automática

El resto de los caminos de devolución (arrepentimiento, cancelación del vendedor, reclamos, pago tardío de una reserva cancelada y pago doble) están cubiertos por los tests automáticos, que simulan las respuestas de Mercado Pago (capítulo 08).

## Camino a producción

Antes de operar con dinero y usuarios reales:

1. **Consulta legal.** Confirmar que cobrar solo la comisión deja a la plataforma fuera del registro del BCRA y de las obligaciones de la UIF, y definir su responsabilidad como intermediario (Ley 24.240).
2. **Derecho de arrepentimiento.** Consultar si la solución de "Ver contacto" alcanza, si son válidas las 48 horas para reclamar (Ley 24.240, art. 10 bis) y agregar el botón de arrepentimiento en la página de inicio.
3. **Ubicación de la sucursal.** El QR presencial exige una. La plataforma carga el centro de la localidad del vendedor; hay que confirmar con Mercado Pago que lo acepta para personas sin comercio.
4. **Activar las credenciales de producción** de Checkout Pro, con su webhook y su clave secreta, y reemplazar las de prueba en Vercel.
5. **Permitir cuentas reales**, quitando la variable `MP_QR_PRUEBA`.
6. **Pasar Vercel al plan Pro**, porque el plan gratuito es solo para uso no comercial. También permite revisar los vencimientos más de una vez por día.
7. **Definir quién atiende los reclamos.** El criterio está en RN-30.

Si más adelante se quisiera volver a proteger el precio, las alternativas son las de la decisión 002: retención propia con inscripción en el BCRA, reserva de valores (solo con tarjeta de crédito) o pago dividido de Mercado Pago.
