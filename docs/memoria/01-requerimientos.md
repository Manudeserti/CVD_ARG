# 01 · Requerimientos

> Borrador. Basado en el protocolo final (presentado el 09/09/2026, con correcciones del 14/09) y en las decisiones [001](../decisiones/001-stack-frontend.md), [004](../decisiones/004-comision-por-adelantado.md), que reemplazó la retención del pago por una comisión por adelantado, y [005](../decisiones/005-rediseno-de-la-comision.md), que redefinió sus reglas. Los objetivos específicos (OE) están en el [capítulo 00](00-introduccion-objetivos-metodologia.md), los casos de uso (CU) en el [capítulo 06](06-casos-de-uso.md) y los casos de prueba en el [capítulo 08](08-plan-de-pruebas.md).

## Actores

- **Visitante:** persona sin sesión. Solo puede navegar el catálogo.
- **Comprador o receptor:** usuario registrado que reserva un artículo.
- **Vendedor o donante:** usuario registrado que publica un artículo. Un mismo usuario cumple ambos roles en distintas operaciones.
- **Administrador:** gestiona el listado de instituciones y resuelve las solicitudes de colegios y los reclamos.
- **Mercado Pago:** sistema externo que procesa el pago de la comisión y el del precio, y autoriza la vinculación de la cuenta del vendedor.
- **Planificador de tareas:** sistema externo que dispara los vencimientos una vez por día. En el prototipo es Vercel Cron.

## Requerimientos funcionales del prototipo

| Código | Requerimiento | Objetivo | Caso de uso | Estado |
|---|---|---|---|---|
| RF-01 | Registro e inicio de sesión con correo y contraseña | OE-4, OE-5 | CU-01, CU-02 | Hecho |
| RF-02 | Publicar artículos de tipo venta (precio > 0) o donación (sin precio), con categoría, talle, institución e imágenes | OE-4 | CU-04 | Hecho |
| RF-03 | Catálogo público con filtros combinables: provincia, ciudad, institución, categoría, tipo y talle | OE-3 | CU-03 | Hecho |
| RF-04 | Ver y dar de baja las publicaciones propias | OE-4 | CU-06 | Hecho |
| RF-05 | Iniciar una compra o solicitud de donación, que reserva el artículo | OE-5 | CU-07 | Hecho |
| RF-06 | Pagar con Mercado Pago, dentro de las 24 horas de la reserva, la comisión de la plataforma (5 % del precio) para confirmar una compra | OE-5 | CU-08 | Hecho (probado en el entorno de pruebas) |
| RF-07 | Generar un código QR de entrega para quien recibe una donación o paga una venta en efectivo. Lo escanea quien entrega, para cerrar la operación | OE-6 | CU-10, CU-11 | Hecho (cámara probada en celulares reales el 09/11/2026) |
| RF-08 | Compartir los datos de contacto de la contraparte: en las ventas, cuando el comprador, con la comisión pagada, pide verlos; en las donaciones, desde la reserva | OE-7 | CU-09 | Hecho |
| RF-09 | Cancelar una operación no concretada. Antes de ver el contacto, la comisión pagada se devuelve en el momento | OE-5 | CU-12, CU-24, CU-25 | Hecho (devolución verificada con dinero real, ver cap. 04) |
| RF-10 | Vencer automáticamente las reservas sin pagar o sin ver el contacto (24 horas cada una), las operaciones sin concretar (7 días en ventas, 4 en donaciones) y los reclamos sin responder (48 horas) | OE-5 | CU-14 | Hecho |
| RF-11 | Historial de operaciones del usuario | OE-5 | CU-13 | Hecho |
| RF-12 | Alta, edición y baja de instituciones por un administrador | OE-3 | CU-15 | Hecho (solo por API, sin pantalla) |
| RF-13 | Pedir el alta de un colegio que no está en la lista al publicar (funcionalidad opcional del protocolo) | OE-3, OE-4 | CU-05, CU-16 | Hecho |
| RF-14 | Vincular la cuenta de Mercado Pago del vendedor, para que cobre sus ventas con QR. Es opcional | OE-5 | CU-17 | Hecho (probado con una cuenta real el 02/12/2026) |
| RF-15 | Generar un código QR de cobro por el precio, de la cuenta del vendedor, y cerrar la venta cuando se paga | OE-6 | CU-18 | Hecho (probado con dinero real el 02/12/2026) |
| RF-16 | Extender 7 días, una sola vez, el plazo del encuentro de una venta | OE-5 | CU-19 | Hecho |
| RF-17 | Avisar que el comprador no fue al encuentro, para liberar el artículo | OE-5 | CU-20, CU-25 | Hecho |
| RF-18 | Reclamar la comisión con un formulario cuando falló el vendedor, responder el reclamo y resolverlo (el protocolo lo preveía dentro del panel de administración opcional) | OE-5 | CU-21 a CU-25 | Hecho |
| RF-19 | Volver a publicar un artículo que quedó en pausa | OE-4 | CU-06 | Hecho |
| RF-20 | Mostrar en cada venta publicada cuántas ventas concretó el vendedor y cuántas fallaron por su culpa | OE-7 | CU-03 | Hecho |

## Funcionalidades opcionales no implementadas

Alertas automáticas por correo, panel de administración completo (se hicieron las pantallas de solicitudes y de reclamos) y calificación con estrellas o comentarios (se hizo una reputación simple, RF-20). Fuera de alcance: envíos por correo y procesar pagos en efectivo.

## Reglas de negocio

| Código | Regla |
|---|---|
| RN-01 | Una venta tiene precio mayor a 0; una donación no tiene precio ni comisión. |
| RN-02 | Un usuario no puede comprar su propio artículo. |
| RN-03 | Un artículo reservado no puede ser tomado por otro comprador, incluso si dos lo intentan al mismo tiempo. |
| RN-04 | El código de entrega lo ve únicamente quien recibe el artículo: en una donación, desde la reserva; en una venta, desde que ve el contacto. |
| RN-05 | Solo quien entrega el artículo, el donante o el vendedor, puede escanear el código de entrega. |
| RN-06 | El código de entrega se puede escanear mientras la donación está pendiente, o mientras la venta está en curso y con el contacto visto. |
| RN-07 | El pago del precio con el código de cobro, o el escaneo del código de entrega, prueba la entrega. Después, la operación no se puede cancelar ni reclamar. |
| RN-08 | Cualquiera de las partes puede cancelar una operación en curso. Antes de ver el contacto, la comisión pagada se devuelve completa y sin dar motivos. Después, no se devuelve si cancela el comprador; si cancela el vendedor, el comprador puede pedirla (RN-23). |
| RN-09 | Una venta reservada se cancela si la comisión no se paga en 24 horas. Con la comisión pagada, se cancela y se devuelve si el comprador no ve el contacto en 24 horas. Con el contacto visto, vence a los 7 días: la comisión no se devuelve y el artículo queda en pausa. Una donación se cancela a los 4 días. |
| RN-10 | En una venta, los datos de contacto se comparten cuando el comprador, con la comisión pagada, pide verlos. En ese momento los ven las dos partes y empieza a correr el plazo de 7 días. En una donación se comparten desde la reserva. Se siguen viendo mientras hay un reclamo abierto y con la operación concretada. |
| RN-11 | Una publicación con una operación en curso no se puede dar de baja. |
| RN-12 | Un usuario puede tener como máximo 3 donaciones pendientes de retirar a la vez. Las ventas no tienen tope. |
| RN-13 | Una venta tiene precio mayor a 0 y una donación precio 0; la base de datos lo garantiza con una restricción. |
| RN-14 | Una publicación tiene como máximo 5 fotos (JPG, PNG o WebP, hasta 5 MB cada una), y todas tienen que haber sido subidas por su autor. |
| RN-15 | Una publicación que pide el alta de un colegio no aparece en el catálogo hasta que se resuelve la solicitud. Si el colegio se acepta, se publica. Si ya existía con otro nombre, se le asigna el correcto, se publica y se avisa al dueño. Si no existe, queda en borrador para que el dueño elija otro. |
| RN-16 | El catálogo y el detalle son públicos. Reservar, publicar y ver las operaciones propias requieren sesión. |
| RN-17 | Vincular la cuenta de Mercado Pago no es obligatorio para vender. Sin ella, el vendedor cobra solo en efectivo. |
| RN-18 | La comisión es un cargo aparte: no es una seña ni forma parte del precio. Se paga sin medios en efectivo. Antes de pagarla, y otra vez antes de ver el contacto, se le avisa al comprador que después de verlo no se devuelve si se arrepiente o no va. |
| RN-19 | El código de cobro solo lo genera y lo ve el vendedor, con el contacto visto y por el precio completo. Vale 15 minutos, y mientras haya uno vigente no se genera otro. |
| RN-20 | Una venta se cierra solo si Mercado Pago confirma que se pagó el código de esa operación por el precio exacto, o si el vendedor escanea el código de entrega del comprador. |
| RN-21 | Cualquiera de las partes puede extender 7 días el plazo de una venta con el contacto visto, una sola vez por operación. |
| RN-22 | Si el vendedor avisa que el comprador no fue, el artículo vuelve al catálogo y la comisión no se devuelve. |
| RN-23 | El comprador puede reclamar la comisión una sola vez por operación: mientras está en curso y con el contacto visto, o hasta 48 horas después de que venció, de que canceló el vendedor o de que este avisó que no fue. Tiene que indicar un motivo y contar qué pasó. Si el artículo no era lo publicado, además tiene que subir una foto. |
| RN-24 | El vendedor tiene 48 horas para responder un reclamo. Si lo confirma o no responde, se devuelve la comisión. Si lo niega, decide un administrador que no sea parte de la operación. Si el motivo es que canceló el vendedor, se devuelve en el momento, sin esperar respuesta. |
| RN-25 | Un reclamo sobre una operación en curso la cierra y deja el artículo en pausa. El vendedor decide si lo vuelve a publicar. |
| RN-26 | Antes de cancelar, de confirmar una entrega en efectivo, de avisar que el comprador no fue o de reclamar, se anula el último código de cobro, si todavía se podía pagar. Si no se puede anular, la acción se rechaza. Los vencimientos esperan al día siguiente. |
| RN-27 | Si la comisión se paga dos veces, o cuando la reserva ya estaba cancelada, se devuelve lo que está de más. |
| RN-28 | Quien se arrepiente antes de ver el contacto, o deja pasar las 24 horas, no puede volver a reservar el mismo artículo. |
| RN-29 | La reputación del vendedor se calcula con sus operaciones. Suma una venta fallida cada vez que se devuelve la comisión por un reclamo. |
| RN-30 | Criterio del administrador: el primer reclamo del comprador se devuelve. Desde el segundo no, salvo que la foto sea clara o que el vendedor ya tenga ventas fallidas. |

## Requerimientos no funcionales

| Código | Atributo | Requerimiento | Justificación |
|---|---|---|---|
| RNF-01 | Seguridad | Las contraseñas se guardan con bcrypt y salt propio; nunca en texto plano | Una filtración de la base no debe exponer las contraseñas |
| RNF-02 | Seguridad | La sesión usa un JWT firmado con HS256 que vence a las 2 horas | Limita el daño de un token robado |
| RNF-03 | Seguridad | Después de 5 intentos de login fallidos seguidos, la cuenta se bloquea 15 minutos | Dificulta probar contraseñas por fuerza bruta |
| RNF-04 | Seguridad | Sin sesión válida una ruta privada responde 401, y sin el rol o la pertenencia necesarios responde 403. La API solo acepta pedidos del navegador desde el dominio del frontend | Cada operación solo la hacen quienes corresponde |
| RNF-05 | Seguridad | Los errores internos no exponen detalles al cliente; quedan en los logs | No dar información útil a un atacante |
| RNF-06 | Consistencia | Los cambios de estado de dinero y artículos se hacen en una única transacción de base de datos con bloqueo de fila; un artículo no puede tener dos operaciones en curso | Se maneja dinero: no pueden quedar estados intermedios |
| RNF-07 | Integridad de pagos | Un aviso de pago, de la comisión o del precio, solo se acepta con firma HMAC-SHA256 válida y confirmando el pago contra Mercado Pago; procesarlo más de una vez no cambia el resultado | Nadie debe poder simular un pago, y Mercado Pago reintenta los avisos |
| RNF-08 | Usabilidad | La interfaz funciona sin desplazamiento horizontal en anchos de 390, 820 y 1440 píxeles | El cobro y la entrega ocurren en el encuentro, con el celular |
| RNF-09 | Compatibilidad | El escaneo funciona con la cámara de un celular desde el navegador, sin instalar una aplicación | Reduce la fricción en el encuentro |
| RNF-10 | Desempeño | El catálogo responde en menos de 3 segundos con 100 publicaciones (meta a confirmar, todavía sin medir) | El catálogo es la operación más frecuente |
| RNF-11 | Costo | La infraestructura funciona en los planes gratuitos de Supabase y Vercel | Factibilidad económica del protocolo |
| RNF-12 | Seguridad | Las credenciales de Mercado Pago de los vendedores se guardan cifradas, con una clave que no está en la base | Una copia de la base no debe alcanzar para operar sus cuentas |
| RNF-13 | Privacidad | La sucursal que exige Mercado Pago se carga con el centro de la localidad del vendedor, nunca con su domicilio | Mercado Pago puede mostrarla en su mapa |

## Restricciones

| Código | Restricción |
|---|---|
| R-01 | Dedicación estimada de 200 horas, un único desarrollador y entrega prevista para el 26/12/2026 |
| R-02 | Prototipo académico: no opera con público real. La comisión se paga en el entorno de pruebas de Mercado Pago. Con un vendedor de prueba vinculado, Mercado Pago rechazó la creación del código de cobro, así que ese paso se verificó con cobros reales de $ 100 entre personas conocidas (capítulo 04) |
| R-03 | Infraestructura sin costo: Vercel limita las tareas programadas a una ejecución diaria en el plan gratuito, así que los vencimientos se procesan una vez por día |
| R-04 | Backend monolítico y arquitectura cliente-servidor, según lo definido en el protocolo |
| R-05 | El intercambio es siempre presencial; no se integran servicios de envío |
| R-06 | La comisión se paga en Mercado Pago y sin efectivo. El precio, con un código QR de Mercado Pago o en efectivo. Del efectivo no queda más comprobante que el escaneo |
| R-07 | La plataforma no custodia el precio del artículo: va directo del comprador al vendedor, porque custodiarlo tiene exigencias del BCRA y de la UIF (decisiones 002 y 004) |
