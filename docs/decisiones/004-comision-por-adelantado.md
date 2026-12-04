# 004 · Comisión por adelantado y pago en el encuentro

**Fecha:** 02/12/2026 · **Estado:** Definida por el autor · publicada el 02/12/2026

> Reemplaza a la decisión [002](002-retencion-de-fondos.md).
>
> El 03/12/2026 se rediseñaron las formas de pago y las reglas de la comisión (decisión [005](005-rediseno-de-la-comision.md)), y se publicaron el mismo día.

## Contexto

Retener el precio del artículo obliga a la plataforma a custodiar dinero de terceros, con las exigencias del BCRA y de la UIF que detalla la decisión 002. En la reunión del 02/12/2026 se plantearon al director dos caminos sin retención: que cada vendedor indique cómo cobrar, o imponer un link o QR de Mercado Pago de la cuenta del vendedor.

Con el primero, nada compromete al comprador a ir al encuentro. Con el segundo, si la plataforma cobra su comisión dentro de ese mismo pago, depende de una función que Mercado Pago puede no habilitar para el QR presencial.

## Opciones evaluadas

| Opción | ¿Custodia dinero de terceros? | Motivo |
|---|---|---|
| Retención propia (002) | Sí | Es lo que se busca evitar |
| Reserva de valores con split | No | Descartada: la reserva exige tarjeta de crédito, poco usada para este tipo de compra |
| El vendedor indica cómo cobrar | No | Queda como último respaldo |
| Cobro de Mercado Pago con la comisión incluida | No | No está claro que la comisión funcione en el QR presencial |
| **Comisión por adelantado y resto con QR** | No | Elegida: la plataforma cobra solo su comisión |

## Decisión

1. El vendedor pone un precio. El comprador ve el precio más la comisión del 5 %.
2. El comprador reserva el artículo y tiene **24 horas** para pagar **solo la comisión** a la plataforma, con Checkout Pro y sin efectivo (Rapipago o Pago Fácil), porque se acredita tarde. Si no la paga, la reserva se cancela y el artículo vuelve al catálogo.
3. Antes de pagar, la aplicación avisa que la comisión no se devuelve si el comprador se arrepiente o no va.
4. Con la comisión pagada, cada parte ve el contacto de la otra y arreglan el encuentro **entre ellas**. La aplicación no registra la fecha.
5. En el encuentro, el comprador revisa el artículo **antes de pagar**.
6. El vendedor muestra un QR de Mercado Pago de su propia cuenta y el comprador le paga el precio. **Ese pago cierra la venta**, sin otro escaneo.

Para vender, el vendedor tiene que haber vinculado su cuenta de Mercado Pago.

La comisión es un cargo aparte: no es una seña ni forma parte del precio, y así se la nombra en la aplicación.

Las donaciones no cambian: no tienen precio ni comisión.

**Cómo se genera el QR:**

- **Plan A:** QR presencial de Mercado Pago, único por operación.
- **Plan B:** link de pago de Checkout Pro de la cuenta del vendedor, dibujado como QR. Se usa si el plan A falla en la prueba del 05/12.
- **Último respaldo:** el vendedor indica cómo cobrar.

## Reglas de la comisión

El corte es el pago. Antes, cancelar no cuesta nada. Después, la comisión se devuelve solo si falla el vendedor.

| Qué pasó después de pagar la comisión | Comisión |
|---|---|
| Se pagó el artículo con el QR | Queda para la plataforma |
| El comprador se arrepintió, no pudo ir o no fue | Se pierde |
| Venció la reserva y nadie hizo nada | Se pierde |
| El vendedor cancela | Se devuelve |
| El comprador reclama y el vendedor lo confirma | Se devuelve |
| El comprador reclama y el vendedor lo niega o no responde | Decide el administrador |

**Por qué no alcanza con cancelar:** después del pago las partes tienen sus contactos. Si cancelar devolviera la comisión, podrían arreglar en efectivo y recuperarla.

**Reclamos:**

- El comprador puede reclamar que el vendedor no fue, que no responde o que el artículo no era lo publicado. Es un solo reclamo por operación y tiene que explicar qué pasó.
- Que el vendedor no responda no devuelve la comisión automáticamente: si cobró en efectivo, le alcanzaría con callarse.
- Si el comprador no va, el vendedor lo avisa ("No vino") y libera el artículo. La comisión no se devuelve, pero el comprador puede reclamar.
- Si la reserva vence, el artículo no vuelve solo al catálogo, porque puede haberse vendido: el vendedor decide si lo publica de nuevo.

## Plazos

| Plazo | Duración |
|---|---|
| Pagar la comisión | 24 horas desde la reserva |
| Encontrarse y pagar | 7 días desde el pago de la comisión |
| Extensión | 7 días más, una sola vez, a pedido de cualquiera de las partes |
| Reclamar | Hasta 48 horas después del vencimiento o del aviso "No vino" |
| Responder un reclamo | 48 horas |
| QR presencial | 15 minutos; el vendedor puede generar otro cuantas veces haga falta |

Los vencimientos se revisan una vez por día, así que pueden aplicarse hasta un día después.

## Alternativas descartadas

- **Registrar la fecha del encuentro en la aplicación:** las partes ya tienen sus contactos, y cargarla es un paso de más.
- **Devolver la comisión según el motivo que elija quien cancela:** era fácil de esquivar.
- **Poner el corte en el momento de ver el contacto:** permitía arrepentirse después de pagar, pero sumaba un paso y otro plazo, y el artículo quedaba bloqueado si el comprador no hacía nada.

## Límites conocidos

- Las partes pueden ponerse de acuerdo: pagan en efectivo y el vendedor cancela o confirma el reclamo. Solo se evitaría no devolviendo nunca, y eso castigaría al comprador cuando falla el vendedor.
- Al vendedor que falta no le cuesta dinero.
- Mercado Pago le descuenta al vendedor. En dos cobros reales de $ 100 se acreditaron $ 96,03 (pagado con dinero en cuenta) y $ 89,39 (con tarjeta de crédito). En los dos hubo $ 3,00 de retención de Ingresos Brutos (SIRTAC, cuenta no inscripta en Buenos Aires); el resto es el cargo de Mercado Pago: $ 0,97 y $ 7,61. No se encontró cómo excluir la tarjeta al crear el QR.
- Alguien tiene que revisar los reclamos.
- En las compras a distancia hay un derecho de arrepentimiento de 10 días, y estas reglas no prevén devolver la comisión por arrepentirse. Hay que resolverlo antes de operar con público real. Es un relevamiento general, no asesoramiento legal.

## Por confirmar

- Cómo se formaliza el cambio: la retención figura en el objetivo del protocolo.
- Qué ubicación cargar en la sucursal que exige el QR presencial. Se propone el centro de la localidad del vendedor, sin su domicilio. Falta consultar a Mercado Pago; en el prototipo se usan cuentas de prueba.

## Prueba realizada

El 02/12/2026 se generó un link de pago con la cuenta de prueba y se dibujó como QR. El autor lo leyó con la cámara del celular y con el lector de la aplicación de Mercado Pago, y funcionó en los dos casos. No se hizo el pago.

El mismo día se probó el QR presencial (plan A):

| Prueba | Resultado |
|---|---|
| QR de $ 1.000 con cuentas de prueba, desde la computadora del autor | Pagado; la venta se cerró |
| QR de $ 100 reales, desde la computadora del autor | Pagado; la venta se cerró |
| Página publicada: vincular una cuenta real, cobrar $ 100 y recibir el aviso de Mercado Pago | Pagado; la venta se cerró sola |
| Página publicada: comisión con cuentas de prueba | Pagada; no ofrece Rapipago ni Pago Fácil |
| Página publicada: QR con un vendedor de prueba vinculado | Mercado Pago no creó la orden (`merchant_order_creation_error`). La causa no está confirmada: se sospecha de combinar una aplicación de una cuenta real con un vendedor de prueba |

Con esto, el plan B no hace falta.

## Consecuencias

- La plataforma deja de custodiar el precio del artículo, que va directo del comprador al vendedor.
- El comprador pierde la protección de la retención. A cambio, paga el precio recién con el artículo a la vista.
- Se reutilizan Checkout Pro, el webhook y las devoluciones, ahora para la comisión.
- Hay que agregar la vinculación de la cuenta del vendedor, el QR de pago, la extensión del plazo, el aviso "No vino" y los reclamos, que resuelve el administrador desde su panel.
- Cambian los requerimientos, los casos de uso, los diagramas y el plan de pruebas (capítulos 00 a 08 de la memoria).
