# 005 · Rediseño de la comisión

**Fecha:** 03/12/2026 · **Estado:** Definida por el autor · probada en una base local · **publicada** y probada en la página con una venta en efectivo

> Cambia las formas de pago y las reglas de la comisión de la decisión [004](004-comision-por-adelantado.md). Se publicó el 03/12/2026.

## Contexto

Después de cambiar la retención por la comisión por adelantado, quedaron cuatro problemas:

1. **El motivo del cobro.** Con la retención, la comisión pagaba una compra segura. Sin ella, hay que redefinir qué se cobra.
2. **El vendedor también prefiere el efectivo.** Mercado Pago le descuenta de cada cobro. Como la venta solo se cierra con el QR, quien cobra en efectivo tiene que cancelar, y cancelar le devuelve la comisión al comprador.
3. **El acuerdo entre las partes.** Pueden arreglar por afuera y recuperar la comisión. No se puede impedir, solo lograr que no convenga.
4. **La devolución.** El director pidió definirla bien y evitar falsas transacciones.

## Criterios

- La prioridad es el ingreso: la plataforma se tiene que mantener sin aportes externos.
- Tiene que ser simple. La molestia es para quien reclama, no para quien compra.
- No se confía en la palabra de ninguna de las partes.

## Qué paga la comisión

Una **reserva con respaldo**: la plataforma guarda el artículo, muestra el contacto del vendedor y devuelve la comisión si el vendedor falla. Sigue siendo el 5 % del precio.

La encuesta preguntó: "Sabiendo que no perdés tu plata si el vendedor se ausenta o si el artículo no estaba como en la foto, ¿Estarías dispuesto/a a pagar una pequeña comisión por esa tranquilidad?". Los dos casos que nombra son los que dan derecho a pedir la devolución. Falta agregar el porcentaje que respondió que sí. La pregunta no dice si "tu plata" es el precio o la comisión.

## Decisión

**La compra:**

1. El comprador reserva y tiene 24 horas para pagar la comisión.
2. Con la comisión pagada, todavía nadie ve el contacto del otro. El comprador tiene 24 horas para tocar **"Ver contacto"** o arrepentirse. Si no hace nada, la reserva se cancela, la comisión se devuelve y el artículo vuelve al catálogo.
3. Al tocarlo, las partes ven sus contactos y arreglan el encuentro. Tienen 7 días desde ese momento, con una extensión de 7.
4. En el encuentro, el comprador revisa el artículo antes de pagar.
5. Le paga al vendedor de una de estas formas:
   - **QR de Mercado Pago** del vendedor: el pago cierra la venta.
   - **Efectivo:** el comprador muestra su código de entrega y el vendedor lo escanea, como en las donaciones.
6. Con la venta cerrada ya no se puede cancelar ni reclamar.

Vincular la cuenta de Mercado Pago deja de ser obligatorio para vender. Quien no la vincula cobra solo en efectivo.

**La devolución antes de ver el contacto:** completa, sin formulario ni motivo. Quien se arrepiente no puede volver a reservar el mismo artículo.

**La devolución después de ver el contacto:** se devuelve dinero, y solo si el comprador la pide con un formulario. Puede pedirla mientras la operación está en curso, o hasta 48 horas después de que venció, de que canceló el vendedor o de que este avisó que el comprador no fue.

| Qué pasó | Comisión | Qué tiene que hacer el comprador |
|---|---|---|
| Se arrepiente o no puede ir | No se devuelve | – |
| El vendedor cancela | Se devuelve | Pedirla, sin foto y sin esperar respuesta |
| El vendedor no fue | Según la respuesta del vendedor | Contar qué pasó |
| El artículo no era como en la foto | Según la respuesta del vendedor | Contar qué pasó y subir una foto |
| La venta se cerró | No se devuelve | – |
| Venció el plazo y nadie escaneó ni reclamó | No se devuelve | – |

| Respuesta del vendedor | Resultado |
|---|---|
| Acepta | Se devuelve |
| No contesta en 48 horas | Se devuelve |
| Lo niega | Decide el administrador |

**Regla del administrador:** el primer reclamo del comprador se devuelve. Desde el segundo no, salvo que la foto sea clara o que el vendedor ya tenga operaciones fallidas.

**La reputación:** la publicación muestra una línea calculada con las operaciones existentes, por ejemplo "12 ventas concretadas · 1 fallida por el vendedor". Se suma una fallida cada vez que se devuelve la comisión por una falla del vendedor.

Las donaciones no cambian.

## Detalles definidos al programar

- **El vendedor cancela antes de que el comprador vea el contacto:** la comisión se devuelve sola y no suma una fallida. El comprador puede volver a reservar.
- **Si pasan las 24 horas sin ver el contacto**, cuenta como arrepentimiento: ese comprador no puede volver a reservar el mismo artículo. Si no, se podría bloquear un artículo sin pagar nada.
- **"El vendedor no responde"** sigue siendo un motivo de reclamo, con las mismas reglas que "no fue".
- **El panel del administrador** muestra la foto, cuántas veces reclamó antes el comprador y cuántas fallidas tiene el vendedor. Los pedidos porque canceló el vendedor no cuentan como reclamos anteriores.
- **Los plazos se revisan una vez por día**, así que las devoluciones automáticas pueden demorar hasta un día más.

## Justificación

- **Efectivo:** la comisión ya está cobrada, así que a la plataforma no le cambia cómo se paga el artículo. El vendedor recibe el precio completo y pierde el motivo para cancelar.
- **Escaneo:** prueba que el comprador aceptó el artículo.
- **Reputación:** le da al vendedor una razón para escanear y para no ayudar a recuperar la comisión.
- **Formulario:** el complot más simple era que el vendedor cancelara. Ahora hay que pedir la devolución y el vendedor suma una fallida.
- **Silencio del vendedor:** en la 004 no devolvía la comisión, porque le convenía callarse. Con la reputación, callarse lo perjudica.

## Alternativas descartadas

- **Aporte voluntario ("cafecito"):** no asegura el ingreso ni compromete al comprador.
- **Devolver con una reserva gratis:** hay que programar saldos y vencimientos, y choca con "no perdés tu plata".
- **Creerle siempre a una de las partes:** las dos pueden mentir o ponerse de acuerdo.
- **Estrellas y comentarios:** más complejo de lo necesario.
- **Reclamar dentro de los 10 días de efectuada la venta:** permitía recuperar la comisión después de una compra normal, y pedir un formulario no reemplaza el derecho de arrepentimiento.

## Para más adelante

- **Fallas ocultas:** pedir la comisión hasta 10 días después de la venta si aparece una falla que no se veía en el encuentro.

## Derecho de arrepentimiento

*Es un relevamiento general, no asesoramiento legal.*

La plataforma le cobra al comprador un servicio contratado por internet, así que se supone que hay una relación de consumo.

| Norma | Qué dice |
|---|---|
| Ley 24.240, art. 34, y Código Civil y Comercial, art. 1110 | Diez días para arrepentirse. No se puede renunciar a este derecho |
| Código Civil y Comercial, art. 1116 | Excepciones. Ninguna habla de un servicio ya prestado |
| Disposición 954/2025, art. 1 | Botón de arrepentimiento a la vista, sin registro previo ni trámites adicionales |
| Disposición 954/2025, art. 3 b) | El artículo 1 no rige si el consumidor "efectivamente haya utilizado o consumido" el servicio |
| Disposición 954/2025, art. 5 | En 24 horas hay que dar un código y tomar las medidas para cumplir el pedido |

**Cómo se resuelve:** tocar "Ver contacto" marca el momento en que el comprador usa el servicio. Antes de tocarlo, la aplicación le avisa que después no se devuelve por arrepentirse.

- **Si no lo tocó**, puede arrepentirse sin trámite. A las 24 horas se le devuelve aunque no lo pida, antes de que se cumplan los 10 días.
- **Si lo tocó**, se aplica la excepción del artículo 3 b) y rigen las reglas de devolución de esta decisión.

El límite de 24 horas evita que el artículo quede bloqueado 10 días.

**Lo que no resuelve:**

- La excepción está en una disposición, que tiene menos jerarquía que la ley, y la ley no la menciona.
- La disposición no dice qué pasa con un servicio que empezó y no terminó. Se podría discutir que ver el contacto es solo una parte.
- El plazo de 48 horas para pedir la devolución por falla del vendedor también tiene que revisarlo un abogado (Ley 24.240, art. 10 bis).
- Falta confirmar que la disposición no se haya modificado después de septiembre de 2025.

El prototipo no opera con público real (R-02). El botón de arrepentimiento en la página de inicio y la consulta legal quedan para el camino a producción.

**Fuentes:** [Ley 24.240](https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/638/texact.htm), [Código Civil y Comercial](https://servicios.infoleg.gob.ar/infolegInternet/anexos/235000-239999/235975/texact.htm), [Disposición 954/2025](https://www.boletinoficial.gob.ar/detalleAviso/primera/330827/20250904), que derogó la Resolución 424/2020.

## Límites conocidos

- Cualquiera puede mentir una vez y recuperar la comisión.
- Las partes todavía pueden ponerse de acuerdo. El vendedor paga el costo con su reputación, pero eso no le importa a quien vende una sola vez.
- Un vendedor honesto puede sumar una fallida injusta.
- Del pago en efectivo no queda comprobante: solo el escaneo.
- El vendedor que niega el reclamo obliga al administrador a decidir sin pruebas.

## Consecuencias

- El sistema publicado, la memoria y los diagramas ya están cambiados. El 03/12/2026 se probó en la página una venta en efectivo completa (CP-40, CP-53 y CP-60), con cuentas de prueba y cámara simulada. Las devoluciones se probaron solo en una base local, porque el entorno de pruebas de Mercado Pago las rechaza.
- Los informes de avance dicen que el precio se paga con QR: falta sumar el efectivo.
- Al director se le había dicho que cancelar antes de las 24 horas devuelve la comisión. Hay que contarle la regla definitiva.
- Se habían estimado de 12 a 16 horas. El 03/12 se registraron 2,8, incluida la definición de las reglas.
