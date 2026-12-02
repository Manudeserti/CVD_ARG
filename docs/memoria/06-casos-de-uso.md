# 06 · Casos de uso

> Borrador. Cada caso se relaciona con los requerimientos del [capítulo 01](01-requerimientos.md).

Los casos de uso siguen el formato completo de Larman (2003, cap. 6). Se escriben en estilo esencial, de caja negra: dicen qué hace el sistema y no cómo lo hace. Lo técnico va en la sección *Tecnología y variaciones*. El escenario principal no tiene condicionales. Cada bifurcación va en *Extensiones*, con el número del paso donde ocurre y una letra (por ejemplo, 4a). Entre casos de uso solo se usa la relación «include» (Larman, 2003, cap. 25).

El nivel de cada caso distingue los **objetivos de usuario**, que son tareas completas con valor para quien las hace, de las **subfunciones**, que son partes de otros casos.

## Diagramas

La figura 6.1 es el diagrama de contexto. Muestra solo los objetivos de usuario, los límites del sistema y sus actores: los principales a la izquierda y el de apoyo a la derecha (Larman, 2003, fig. 6.3). Los actores que son otros sistemas se dibujan como una caja con el estereotipo «actor» (fig. 6.4). Comprador y Vendedor son visitantes registrados, por eso heredan los casos de uso del Visitante.

![Diagrama de casos de uso](diagramas/casos-de-uso.svg)

**Figura 6.1.** Diagrama de casos de uso de contexto. Fuente: elaboración propia.

La figura 6.2 muestra las relaciones «include». Se usan en dos situaciones que describe Larman (2003, cap. 25): para sacar aparte lo que se repite en varios casos de uso (CU-24 y CU-25) y para acortar un caso largo (CU-05). La flecha va del caso base al incluido.

![Diagrama de las relaciones de inclusión](diagramas/casos-de-uso-inclusiones.svg)

**Figura 6.2.** Relaciones de inclusión entre casos de uso. Fuente: elaboración propia.

## Lista actor-objetivo

| Actor | Objetivos |
|---|---|
| Visitante | Registrarse; explorar el catálogo |
| Comprador o receptor | Reservar un artículo; pagar la comisión; extender el plazo del encuentro; cancelar una operación; reclamar la comisión; consultar las operaciones |
| Vendedor o donante | Vincular la cuenta de Mercado Pago; publicar un artículo; gestionar las publicaciones propias; cobrar una venta; confirmar la entrega de una donación; extender el plazo del encuentro; avisar que el comprador no fue; cancelar una operación; responder un reclamo; consultar las operaciones |
| Administrador | Resolver un reclamo; resolver una solicitud de colegio; gestionar las instituciones |
| Planificador de tareas | Vencer las operaciones |

## Lista de casos de uso

| Código | Caso de uso | Nivel | Actor principal | Actores de apoyo | Requerimientos |
|---|---|---|---|---|---|
| CU-01 | Registrarse | Objetivo de usuario | Visitante | | RF-01 |
| CU-02 | Iniciar sesión | Subfunción | Visitante | | RF-01 |
| CU-03 | Explorar el catálogo | Objetivo de usuario | Visitante | | RF-03 |
| CU-04 | Publicar un artículo | Objetivo de usuario | Vendedor | | RF-02 |
| CU-05 | Pedir el alta de un colegio | Subfunción (incluido por CU-04) | Vendedor | | RF-13 |
| CU-06 | Gestionar las publicaciones propias | Objetivo de usuario | Vendedor | | RF-04, RF-13, RF-19 |
| CU-07 | Reservar un artículo | Objetivo de usuario | Comprador | | RF-05 |
| CU-08 | Pagar la comisión | Objetivo de usuario | Comprador | Mercado Pago | RF-06 |
| CU-09 | Ver los datos de contacto | Subfunción | Comprador o Vendedor | | RF-08 |
| CU-10 | Mostrar el código QR de entrega | Subfunción (parte de CU-11) | Receptor | | RF-07 |
| CU-11 | Confirmar la entrega de una donación | Objetivo de usuario | Donante | | RF-07 |
| CU-12 | Cancelar una operación | Objetivo de usuario | Comprador o Vendedor | Mercado Pago | RF-09 |
| CU-13 | Consultar las operaciones | Objetivo de usuario | Comprador o Vendedor | | RF-11 |
| CU-14 | Vencer las operaciones | Objetivo de usuario | Planificador de tareas | | RF-10 |
| CU-15 | Gestionar las instituciones | Objetivo de usuario | Administrador | | RF-12 |
| CU-16 | Resolver una solicitud de colegio | Objetivo de usuario | Administrador | | RF-13 |
| CU-17 | Vincular la cuenta de Mercado Pago | Objetivo de usuario | Vendedor | Mercado Pago | RF-14 |
| CU-18 | Cobrar una venta | Objetivo de usuario | Vendedor | Mercado Pago | RF-15 |
| CU-19 | Extender el plazo del encuentro | Objetivo de usuario | Comprador o Vendedor | | RF-16 |
| CU-20 | Avisar que el comprador no fue | Objetivo de usuario | Vendedor | | RF-17 |
| CU-21 | Reclamar la comisión | Objetivo de usuario | Comprador | | RF-18 |
| CU-22 | Responder un reclamo | Objetivo de usuario | Vendedor | Mercado Pago | RF-18 |
| CU-23 | Resolver un reclamo | Objetivo de usuario | Administrador | Mercado Pago | RF-18 |
| CU-24 | Devolver la comisión | Subfunción (incluida por CU-08, CU-12, CU-22 y CU-23) | El del caso base | Mercado Pago | RF-09, RF-18 |
| CU-25 | Anular el código de cobro | Subfunción (incluida por CU-12, CU-20 y CU-21) | El del caso base | Mercado Pago | RF-09, RF-17, RF-18 |

## Especificación de los casos principales

### CU-03 · Explorar el catálogo

**Actor principal:** Visitante.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Visitante: quiere encontrar rápido uniformes de su colegio y de su talle.
- Vendedor: quiere que su publicación la vean las familias de su colegio.

**Precondiciones:** ninguna.
**Garantías de éxito (postcondiciones):** no cambia ningún dato. Solo se muestran artículos disponibles.

**Escenario principal de éxito**
1. El Visitante indica su provincia, localidad y colegio.
2. El Sistema muestra los artículos disponibles de esa ubicación, de a 20.
3. El Visitante filtra por categoría, tipo y talle, o cambia la ubicación.
4. El Sistema actualiza la lista.

   *El Visitante repite los pasos 3 y 4 hasta encontrar un artículo.*
5. El Visitante abre el detalle de un artículo.
6. El Sistema muestra las fotos, el precio o si es una donación, el talle y el colegio.

**Extensiones**
- 1a. El Visitante ya eligió su ubicación en una visita anterior: el Sistema la recuerda y sigue en el paso 2.
- 2-4a. Ningún artículo coincide: el Sistema informa que no hay artículos con esos filtros.
- 2-4b. El Visitante llega al final de la lista y hay más artículos: el Sistema agrega los 20 siguientes.

**Requisitos especiales:** el catálogo es público (RN-16). Responde en menos de 3 segundos (RNF-10) y se usa sin desplazamiento horizontal en el celular (RNF-08).

**Tecnología y variaciones**
- 1. Las provincias y localidades son las oficiales de Georef. La ubicación elegida se guarda en el navegador.

### CU-04 · Publicar un artículo

**Actor principal:** Vendedor o donante.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere publicar rápido desde el celular y que lo vean las familias de su colegio.
- Comprador: quiere fotos reales y datos correctos, sobre todo el talle y el colegio.
- Plataforma: quiere publicaciones válidas, asociadas a un colegio que exista.

**Precondiciones:** ninguna.
**Garantías de éxito (postcondiciones):** existe una publicación del Vendedor, con sus fotos y un colegio. Aparece en el catálogo, salvo que espere el alta del colegio.

**Escenario principal de éxito**
1. El Vendedor indica título, categoría, talle y tipo de publicación (venta o donación).
2. El Vendedor indica el precio.
3. El Vendedor agrega las fotos del artículo.
4. El Vendedor elige provincia, localidad y colegio.
5. El Sistema valida los datos y registra la publicación como disponible.
6. El Sistema muestra la publicación en el catálogo.

**Extensiones**
- 1a. El Vendedor no se identificó:
  1. El Sistema le pide que se identifique (CU-02).
  2. El Vendedor se identifica y sigue en el paso 1.
- 1b. Es una venta y el Vendedor no vinculó su cuenta de Mercado Pago (RN-17):
  1. El Sistema se lo informa y le ofrece vincularla (CU-17).
  2. El Vendedor la vincula y empieza de nuevo en el paso 1.
- 2a. Es una donación: el Vendedor no indica precio, porque la donación no tiene precio ni comisión (RN-01). Sigue en el paso 3.
- 3a. El Vendedor agrega más de 5 fotos, o una de un formato o tamaño no permitido: el Sistema la rechaza e informa el motivo (RN-14).
- 4a. El colegio no está en la lista: <u>incluye *CU-05 Pedir el alta de un colegio*</u>.
- 5a. El precio no corresponde al tipo de publicación: el Sistema rechaza la publicación e informa el motivo (RN-01).
- 5b. Alguna foto no fue subida por el Vendedor: el Sistema rechaza la publicación (RN-14).

**Requisitos especiales:** se usa desde el celular, sin desplazamiento horizontal (RNF-08).

**Tecnología y variaciones**
- 3. Las fotos se reducen en el navegador y se suben a Supabase Storage con una URL firmada.
- 4. Las provincias y localidades son las oficiales de Georef.

### CU-05 · Pedir el alta de un colegio

**Actor principal:** Vendedor.
**Nivel:** subfunción. Lo incluye CU-04 en su extensión 4a.

**Personal involucrado e intereses**
- Vendedor: quiere publicar aunque su colegio no esté en la lista.
- Administrador: quiere una lista de colegios sin duplicados ni nombres inventados.

**Precondiciones:** el Vendedor está publicando (CU-04) y su colegio no aparece en la lista.
**Garantías de éxito (postcondiciones):** existe una solicitud pendiente para el Administrador. La publicación no aparece en el catálogo hasta que se resuelva (RN-15).

**Escenario principal de éxito**
1. El Vendedor escribe el nombre del colegio.
2. El Sistema registra la publicación como pendiente de colegio y una solicitud de alta para el Administrador.
3. El Sistema le informa al Vendedor que la publicación se verá cuando se acepte el colegio.

### CU-07 · Reservar un artículo

**Actor principal:** Comprador o receptor.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador: quiere asegurarse el artículo antes de que lo tome otra persona.
- Vendedor: quiere que la reserva sea de alguien que va a concretar.
- Plataforma: quiere que el Comprador conozca la comisión antes de reservar y que un artículo nunca tenga dos operaciones a la vez.

**Precondiciones:** el Comprador está viendo el detalle de un artículo (CU-03).
**Garantías de éxito (postcondiciones):** existe una operación pendiente, con el precio congelado y la comisión calculada. El artículo deja de verse en el catálogo.

**Escenario principal de éxito**
1. El Comprador pide reservar el artículo.
2. El Sistema verifica que el artículo siga disponible y que no sea del Comprador.
3. El Sistema registra la operación como pendiente, con el precio del momento y una comisión del 5 %.
4. El Sistema marca el artículo como reservado.
5. El Sistema le presenta al Comprador el pago de la comisión (CU-08).

**Extensiones**
- 1a. El Comprador no se identificó:
  1. El Sistema le pide que se identifique (CU-02).
  2. El Comprador se identifica y sigue en el paso 1.
- 2a. Otra persona reservó el artículo antes: el Sistema lo informa y no registra la operación (RN-03).
- 2b. El artículo es del Comprador: el Sistema rechaza la reserva (RN-02).
- 2c. Es una venta y el Vendedor no tiene vinculada su cuenta de Mercado Pago: el Sistema rechaza la reserva (RN-17).
- 2d. Es una donación y el receptor ya tiene 3 donaciones pendientes: el Sistema rechaza la reserva (RN-12).
- 3a. Es una donación: el Sistema registra la operación sin precio ni comisión (RN-01).
- 5a. Es una donación: el Sistema le muestra al receptor el QR de entrega (CU-10) y los datos de contacto (CU-09). El caso termina.

**Requisitos especiales:** aunque dos personas reserven el mismo artículo al mismo tiempo, solo una lo consigue (RN-03, RNF-06).

**Tecnología y variaciones**
- 2-4. La verificación y el registro se hacen en una sola transacción de base de datos, con bloqueo de fila.

### CU-08 · Pagar la comisión

**Actor principal:** Comprador.
**Actores de apoyo:** Mercado Pago.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador: quiere conocer al Vendedor y arreglar el encuentro, y saber de antemano cuándo pierde la comisión.
- Vendedor: quiere que su contacto lo vea solo quien tiene intención de comprar.
- Plataforma: quiere cobrar su comisión y que nadie pueda simular un pago.

**Precondiciones:** el Comprador tiene una venta pendiente (CU-07).
**Garantías de éxito (postcondiciones):** la operación queda confirmada y con 7 días para el encuentro. Las dos partes ven los datos de contacto de la otra.

**Escenario principal de éxito**
1. El Sistema le informa al Comprador el importe de la comisión y que no se devuelve si se arrepiente o no va (RN-18).
2. El Comprador elige pagar.
3. El Sistema le solicita el cobro de la comisión a Mercado Pago, con vencimiento a 24 horas, y lleva al Comprador a pagar.
4. El Comprador paga en Mercado Pago y vuelve a la plataforma.
5. El Sistema le informa que está confirmando el pago.
6. Mercado Pago le avisa al Sistema que recibió el pago.
7. El Sistema verifica el aviso y confirma el pago con Mercado Pago.
8. El Sistema registra la operación como confirmada y fija el plazo del encuentro.
9. El Sistema les muestra a ambos los datos de contacto (CU-09).

**Extensiones**
- 4a. El Comprador abandona el pago: puede volver a intentarlo mientras la reserva siga vigente.
- 7a. El aviso no es auténtico: el Sistema lo rechaza y no cambia nada (RNF-07).
- 7b. El mismo aviso llega más de una vez: el Sistema lo procesa una sola vez (RNF-07).
- 8a. La operación ya estaba cancelada cuando llegó el pago (RN-27):
  1. <u>Incluye *CU-24 Devolver la comisión*</u>.
  2. El Sistema registra la operación como reembolsada. El caso termina.
- 8b. La comisión ya estaba pagada con otro pago (RN-27): <u>incluye *CU-24 Devolver la comisión*</u>, por el segundo pago. La operación no cambia.

**Requisitos especiales:** el pago solo se acepta con un aviso auténtico y confirmado contra Mercado Pago (RNF-07).

**Tecnología y variaciones**
- 3. Checkout Pro de Mercado Pago, en el entorno de pruebas en el prototipo. No ofrece pagar en efectivo.
- 6. El aviso es un webhook firmado con HMAC-SHA256.
- 9. La vista del Comprador se actualiza sola cuando se confirma el pago.

### CU-11 · Confirmar la entrega de una donación

**Actor principal:** Donante.
**Otros participantes:** Receptor, que muestra el QR (CU-10).
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Receptor: quiere que la donación figure como entregada solo si recibió el artículo.
- Donante: quiere dejar constancia de que lo entregó.
- Plataforma: quiere una prueba de entrega que no se pueda falsificar.

**Precondiciones:** el Donante se identificó. El Donante y el Receptor están juntos, con el artículo.
**Garantías de éxito (postcondiciones):** la entrega queda confirmada y la operación ya no se puede cancelar (RN-07).

**Escenario principal de éxito**
1. El Receptor muestra el QR de entrega (CU-10).
2. El Donante lee el QR desde la operación.
3. El Sistema identifica la operación y verifica que quien lee sea su donante y que esté pendiente.
4. El Sistema registra la operación como concretada y el artículo como vendido.
5. El Sistema les informa a ambos que la entrega quedó confirmada.

**Extensiones**
- 3a. El código no corresponde a ninguna donación: el Sistema informa que es inválido.
- 3b. Quien lee no es el donante de la operación: el Sistema rechaza la lectura (RN-05).
- 3c. La operación ya terminó: el Sistema rechaza la lectura (RN-06).

**Requisitos especiales:** el QR se lee con el celular, sin instalar una aplicación (RNF-09). Solo el Receptor ve el QR (RN-04).

**Tecnología y variaciones**
- 2. El QR se lee con la cámara del celular desde el navegador.
- 4. *Vendido* es el nombre del estado final de un artículo, también cuando se donó.
- 5. La vista del Receptor consulta el estado cada 5 segundos.

### CU-12 · Cancelar una operación

**Actor principal:** Comprador o Vendedor.
**Actores de apoyo:** Mercado Pago.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador: quiere recuperar la comisión si el que cancela es el Vendedor.
- Vendedor: quiere volver a ofrecer el artículo.
- Plataforma: quiere que nadie recupere la comisión después de usar el contacto para arreglar por fuera.

**Precondiciones:** el actor se identificó y es parte de la operación.
**Garantías de éxito (postcondiciones):** la operación queda cerrada y el artículo vuelve al catálogo. La comisión se devuelve solo si estaba pagada y canceló el Vendedor (RN-08). Ningún código de la operación se puede usar.

**Escenario principal de éxito**
1. El actor pide cancelar la operación.
2. El Sistema le informa qué pasa con la comisión y el actor confirma.
3. El Sistema verifica que la operación siga en curso.
4. El Sistema registra la operación como cancelada.
5. El Sistema vuelve a ofrecer el artículo en el catálogo.

**Extensiones**
- 3a. La operación ya terminó: el Sistema rechaza la cancelación (RN-07).
- 3b. Hay un código de cobro que todavía se podría pagar: <u>incluye *CU-25 Anular el código de cobro*</u>. Sigue en el paso 4.
- 4a. La comisión estaba pagada y cancela el Vendedor:
  1. <u>Incluye *CU-24 Devolver la comisión*</u>.
  2. El Sistema registra la operación como reembolsada. Sigue en el paso 5.

**Requisitos especiales:** la cancelación y la devolución se hacen como una sola unidad (RNF-06).

### CU-14 · Vencer las operaciones

**Actor principal:** Planificador de tareas.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere que una reserva abandonada no le bloquee el artículo.
- Comprador: quiere que no se le venza la operación mientras está pagando.
- Plataforma: quiere que no queden operaciones abiertas para siempre.

**Precondiciones:** ninguna.
**Garantías de éxito (postcondiciones):** las operaciones con el plazo vencido quedan cerradas (RN-09).

**Escenario principal de éxito**
1. El Planificador le pide al Sistema que venza las operaciones.
2. El Sistema busca las operaciones en curso con el plazo vencido.
3. El Sistema cancela las que estaban pendientes y vuelve a ofrecer sus artículos en el catálogo.
4. El Sistema registra como vencidas las ventas con la comisión pagada y deja sus artículos en pausa.
5. El Sistema informa cuántas venció.

**Extensiones**
- 1a. El pedido no trae la clave del Planificador: el Sistema lo rechaza.
- 2a. Una operación tiene un código de cobro que todavía se podría estar pagando: el Sistema la deja para la próxima ejecución (RN-26).

**Tecnología y variaciones**
- 1. Vercel Cron llama una vez por día a `GET /vencer` con una clave secreta.

### CU-16 · Resolver una solicitud de colegio

**Actor principal:** Administrador.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere que su publicación salga pronto y con el colegio correcto.
- Administrador: quiere evitar colegios duplicados o inexistentes.

**Precondiciones:** el Administrador se identificó. Hay una solicitud pendiente.
**Garantías de éxito (postcondiciones):** la solicitud queda resuelta y no se puede resolver dos veces. La publicación queda publicada o en borrador.

**Escenario principal de éxito**
1. El Administrador revisa una solicitud pendiente.
2. El Administrador acepta el colegio.
3. El Sistema registra el colegio y lo asigna a la publicación.
4. El Sistema publica el artículo en el catálogo.

**Extensiones**
- 2a. El colegio ya existía con otro nombre:
  1. El Administrador indica cuál es.
  2. El Sistema asigna ese colegio a la publicación y le avisa al dueño con qué colegio quedó. Sigue en el paso 4.
- 2b. El colegio no existe:
  1. El Administrador rechaza la solicitud.
  2. El Sistema pasa la publicación a borrador y le avisa al dueño, que puede elegir otro colegio (CU-06). El caso termina.
- 4a. El dueño dio de baja la publicación mientras esperaba: el Sistema resuelve la solicitud, pero no publica el artículo.

**Requisitos especiales:** solo un usuario con rol de administrador puede resolver solicitudes (RNF-04). Ver RN-15.

### CU-17 · Vincular la cuenta de Mercado Pago

**Actor principal:** Vendedor.
**Actores de apoyo:** Mercado Pago.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere cobrar en su cuenta, sin dar su contraseña ni mostrar su domicilio.
- Comprador: quiere que el Vendedor pueda cobrarle en el encuentro.
- Plataforma: quiere no tocar el dinero de la venta.

**Precondiciones:** el Vendedor se identificó y tiene una cuenta de Mercado Pago.
**Garantías de éxito (postcondiciones):** la cuenta queda vinculada y el Vendedor puede publicar ventas. Si ya tenía otra, la reemplaza.

**Escenario principal de éxito**
1. El Vendedor indica su provincia y su localidad.
2. El Sistema verifica que la localidad exista.
3. El Sistema lleva al Vendedor a Mercado Pago.
4. El Vendedor autoriza en Mercado Pago a la plataforma a generar cobros en su cuenta y vuelve.
5. El Sistema le pide a Mercado Pago la credencial de esa autorización.
6. El Sistema registra en Mercado Pago una sucursal y una caja para los cobros del Vendedor.
7. El Sistema guarda la cuenta y le informa al Vendedor que quedó vinculada.

**Extensiones**
- 2a. La localidad no existe: el Sistema lo informa y vuelve al paso 1.
- 4a. El Vendedor no autoriza: la cuenta no se vincula. El caso termina.
- 5a. Pasaron más de 30 minutos o quien vuelve no es quien empezó: el Sistema rechaza el pedido.
- 5-6a. Mercado Pago no responde o rechaza el pedido: el Sistema informa el error y no guarda nada.

**Requisitos especiales:** la credencial se guarda cifrada (RNF-12). La sucursal lleva el centro de la localidad y nunca el domicilio del Vendedor (RNF-13).

**Tecnología y variaciones**
- 2. Las localidades y sus centros son los de Georef.
- 3-5. Protocolo OAuth 2.0, con código de autorización.
- 5. En el prototipo publicado se aceptan solo cuentas de prueba, salvo en las pruebas con dinero real (R-02).

### CU-18 · Cobrar una venta

**Actor principal:** Vendedor.
**Actores de apoyo:** Mercado Pago.
**Otros participantes:** Comprador, que paga con Mercado Pago, fuera del Sistema.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador: quiere revisar el artículo antes de pagar.
- Vendedor: quiere comprobar que le pagaron antes de entregar el artículo.
- Plataforma: quiere una prueba de que la venta se hizo, sin custodiar el dinero.

**Precondiciones:** el Vendedor se identificó y la comisión está pagada. El Vendedor y el Comprador están juntos, y el Comprador ya revisó el artículo.
**Garantías de éxito (postcondiciones):** el precio está en la cuenta de Mercado Pago del Vendedor. La operación queda concretada y ya no se puede cancelar ni reclamar (RN-07).

**Escenario principal de éxito**
1. El Vendedor pide el código de cobro.
2. El Sistema verifica que la operación esté confirmada y le solicita a Mercado Pago un código por el precio, a nombre del Vendedor.
3. El Sistema muestra el código y hasta cuándo vale.
4. El Comprador lee el código y paga en Mercado Pago.
5. Mercado Pago le avisa al Sistema que recibió el pago.
6. El Sistema verifica el aviso y consulta con Mercado Pago que el pago sea de esta operación y por el precio exacto.
7. El Sistema registra la operación como concretada y el artículo como vendido.
8. El Sistema le informa al Vendedor que recibió el pago.

**Extensiones**
- 2a. La comisión no está pagada o la operación ya terminó: el Sistema rechaza el pedido (RN-19).
- 2b. Ya hay un código vigente: el Sistema muestra ese mismo. Sigue en el paso 4.
- 2c. El código anterior se pagó y el aviso no llegó: sigue en el paso 7.
- 2d. Mercado Pago no genera el código: el Sistema informa el error y no cambia nada.
- 4a. El código vence sin que se pague: el Vendedor pide otro y sigue en el paso 2.
- 4b. El artículo no es lo publicado: el Comprador no paga y puede reclamar la comisión (CU-21).
- 6a. El aviso no es auténtico, el pago es de otra operación o es por otro monto: el Sistema no cambia nada (RN-20).
- 7a. La operación se había cerrado por otro camino sin devolver la comisión: el Sistema la registra igual como concretada y cierra el reclamo, si lo había.
- 7b. La comisión ya se había devuelto: el Sistema deja la operación como estaba.

**Requisitos especiales:** el precio no pasa por la plataforma (R-07). El código se muestra y se lee con el celular (RNF-08).

**Tecnología y variaciones**
- 2. Código QR presencial de Mercado Pago, uno por operación y con 15 minutos de validez.
- 5. El aviso es un webhook firmado con HMAC-SHA256.
- 8. La vista consulta el estado cada 5 segundos.

### CU-20 · Avisar que el comprador no fue

**Actor principal:** Vendedor.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere volver a ofrecer el artículo sin esperar el vencimiento.
- Comprador: quiere poder defenderse si el aviso es falso.

**Precondiciones:** el Vendedor se identificó y la operación está confirmada.
**Garantías de éxito (postcondiciones):** la operación queda cerrada, el artículo vuelve al catálogo y la comisión no se devuelve (RN-22). El Comprador tiene 48 horas para reclamar.

**Escenario principal de éxito**
1. El Vendedor avisa que el Comprador no fue al encuentro.
2. El Sistema le informa que la comisión no se le devuelve al Comprador y el Vendedor confirma.
3. El Sistema registra el aviso, cierra la operación y vuelve a ofrecer el artículo.

**Extensiones**
- 3a. Hay un código de cobro que todavía se podría pagar: <u>incluye *CU-25 Anular el código de cobro*</u>. Sigue en el paso 3.

### CU-21 · Reclamar la comisión

**Actor principal:** Comprador.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador: quiere recuperar la comisión porque falló el Vendedor.
- Vendedor: quiere dar su versión antes de que se decida.
- Plataforma: quiere que el reclamo no sirva para recuperar la comisión de una venta que sí se hizo.

**Precondiciones:** el Comprador se identificó y pagó la comisión de la operación.
**Garantías de éxito (postcondiciones):** el reclamo queda registrado a la espera del Vendedor. Si la operación estaba en curso, el artículo queda en pausa (RN-25).

**Escenario principal de éxito**
1. El Comprador pide reclamar.
2. El Comprador elige el motivo y cuenta qué pasó.
3. El Sistema verifica que la operación admita el reclamo.
4. El Sistema registra el reclamo y deja el artículo en pausa.
5. El Sistema les muestra a ambos el reclamo y hasta cuándo puede responder el Vendedor.

**Extensiones**
- 3a. Ya hubo un reclamo, pasó el plazo o la operación se concretó: el Sistema rechaza el reclamo (RN-23).
- 3b. Hay un código de cobro que todavía se podría pagar: <u>incluye *CU-25 Anular el código de cobro*</u>. Sigue en el paso 4.
- 4a. La operación había vencido o el Vendedor había avisado que el Comprador no fue: el Sistema registra el reclamo y no cambia el artículo, porque puede tener otra reserva.

**Tecnología y variaciones**
- 2. Los motivos son tres: el Vendedor no fue, no responde, o el artículo está roto o no es lo publicado.

### CU-22 · Responder un reclamo

**Actor principal:** Vendedor.
**Actores de apoyo:** Mercado Pago.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Vendedor: quiere dar su versión.
- Comprador: quiere una respuesta rápida.

**Precondiciones:** el Vendedor se identificó. Hay un reclamo abierto sobre su operación, sin responder.
**Garantías de éxito (postcondiciones):** la respuesta queda registrada. Si el Vendedor confirmó el reclamo, la comisión se devuelve.

**Escenario principal de éxito**
1. El Sistema le muestra al Vendedor el motivo del reclamo y lo que contó el Comprador.
2. El Vendedor confirma que es cierto.
3. <u>Incluye *CU-24 Devolver la comisión*</u>.
4. El Sistema cierra el reclamo y registra la operación como reembolsada.

**Extensiones**
- 2a. El Vendedor niega el reclamo:
  1. El Vendedor cuenta qué pasó.
  2. El Sistema registra su respuesta y pasa el reclamo al Administrador (CU-23). El caso termina.
- 2b. El Vendedor no responde en 48 horas: el Sistema pasa el reclamo al Administrador (RN-24). Puede responder igual mientras el Administrador no decida.

### CU-23 · Resolver un reclamo

**Actor principal:** Administrador.
**Actores de apoyo:** Mercado Pago.
**Nivel:** objetivo de usuario.

**Personal involucrado e intereses**
- Comprador y Vendedor: quieren una decisión que tenga en cuenta las dos versiones.
- Plataforma: quiere que nadie decida sobre su propia operación.

**Precondiciones:** el Administrador se identificó. Hay un reclamo que el Vendedor negó o no respondió en 48 horas.
**Garantías de éxito (postcondiciones):** el reclamo queda resuelto y no se puede resolver dos veces.

**Escenario principal de éxito**
1. El Sistema le muestra al Administrador los reclamos pendientes, con lo que dijo cada parte y sus correos.
2. El Administrador decide devolver la comisión.
3. <u>Incluye *CU-24 Devolver la comisión*</u>.
4. El Sistema cierra el reclamo y registra la operación como reembolsada.

**Extensiones**
- 2a. El Administrador rechaza el reclamo: el Sistema lo cierra sin devolver la comisión y registra la operación como cancelada. El caso termina.
- 2b. El Administrador es parte de la operación: el Sistema rechaza su decisión (RN-24).

**Requisitos especiales:** solo un usuario con rol de administrador puede resolver reclamos (RNF-04).

### CU-24 · Devolver la comisión

**Actor principal:** el del caso base.
**Actores de apoyo:** Mercado Pago.
**Nivel:** subfunción. La incluyen CU-08, CU-12, CU-22 y CU-23.

**Personal involucrado e intereses**
- Comprador: quiere recibir la devolución completa.
- Plataforma: quiere no devolver dos veces y no registrar una devolución que no ocurrió.

**Precondiciones:** la comisión está pagada.
**Garantías de éxito (postcondiciones):** Mercado Pago aceptó devolverle la comisión al Comprador.

**Escenario principal de éxito**
1. El Sistema le pide a Mercado Pago la devolución del pago.
2. Mercado Pago informa que la aceptó.

**Extensiones**
- 1a. Ya se había pedido la misma devolución: Mercado Pago no devuelve dos veces. Sigue en el paso 2.
- 2a. Mercado Pago rechaza la devolución: el Sistema informa el error y el caso base no cambia nada.

**Tecnología y variaciones**
- 1. El pedido lleva una clave de idempotencia. Se hace antes de modificar la base de datos.

### CU-25 · Anular el código de cobro

**Actor principal:** el del caso base.
**Actores de apoyo:** Mercado Pago.
**Nivel:** subfunción. La incluyen CU-12, CU-20 y CU-21.

**Personal involucrado e intereses**
- Comprador: quiere no pagar una operación que ya se cerró.
- Vendedor: quiere que no se le cierre la operación mientras le están pagando.

**Precondiciones:** el último código de cobro todavía se podría pagar.
**Garantías de éxito (postcondiciones):** el código ya no se puede pagar (RN-26).

**Escenario principal de éxito**
1. El Sistema le pide a Mercado Pago que anule el código.
2. Mercado Pago informa que lo anuló.

**Extensiones**
- 2a. Mercado Pago no lo puede anular, por ejemplo porque lo están pagando: el Sistema informa que hay un pago en curso y el caso base no cambia nada.

## Casos de uso secundarios (formato breve)

| Código | Resumen |
|---|---|
| CU-01 | El Visitante carga sus datos, desde la bienvenida (Registrarse) o cuando una acción le pide cuenta. El Sistema valida el correo y la contraseña (8 caracteres o más), crea la cuenta e inicia la sesión. Si empezó en la bienvenida, sigue en el catálogo con la ubicación elegida; si no, vuelve a la acción que se la pidió. |
| CU-02 | *Subfunción.* El Visitante se identifica con correo y contraseña, desde la bienvenida (Ya tengo cuenta) o cuando una acción le pide cuenta, y el Sistema le abre una sesión de 2 horas. Después de 5 intentos fallidos, la cuenta se bloquea 15 minutos (RNF-02, RNF-03). Al terminar sigue igual que en CU-01. |
| CU-06 | El Vendedor ve sus publicaciones y su estado. Da de baja las que no tienen una operación en curso (RN-11) y elige otro colegio si su solicitud fue rechazada. Vuelve a publicar los artículos que quedaron en pausa por un vencimiento o un reclamo (RN-25). |
| CU-09 | *Subfunción.* Cada parte ve el nombre, el correo y el teléfono de la otra: en las ventas, con la comisión pagada; en las donaciones, desde la reserva (RN-10). |
| CU-10 | *Subfunción de CU-11.* El Receptor ve su QR de entrega mientras la donación está pendiente. La vista se actualiza sola cuando el Donante lo lee. |
| CU-13 | El usuario ve sus operaciones como comprador y como vendedor, con el artículo y el estado. |
| CU-15 | El Administrador crea, edita y borra instituciones. No se puede borrar una institución con publicaciones. En el prototipo se hace por la API, sin pantalla propia. |
| CU-19 | Cualquiera de las partes suma 7 días al plazo del encuentro de una venta con la comisión pagada. El Sistema lo permite una sola vez por operación (RN-21). |

## Referencias

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.
