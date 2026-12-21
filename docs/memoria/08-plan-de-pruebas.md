# 08 · Plan de pruebas

> Borrador. Este capítulo define qué se prueba y cómo. Los resultados de la ejecución final van en el capítulo de resultados del informe.

## Alcance

Se verifican los requerimientos funcionales RF-01 a RF-20, las reglas de negocio RN-01 a RN-30 y los requerimientos no funcionales que se pueden medir. El pago de la comisión se valida en la plataforma publicada, con el entorno de pruebas de Mercado Pago. El cobro con QR se valida con pagos reales de bajo monto, por la restricción R-02. No se prueba el comportamiento con dinero real a escala.

## Tipos de prueba

| Nivel | Qué verifica | Herramienta | Automatizada |
|---|---|---|---|
| Integración de API | Reglas de negocio, permisos y transacciones contra una base PostgreSQL real | pytest con FastAPI TestClient (`backend/tests/test_flujo.py`) | Sí |
| Sistema (punta a punta) | Recorrido completo por la interfaz, con varios usuarios a la vez | playwright-core y Chrome (`frontend/e2e/flujo.mjs`) | Sí |
| Integración externa | Comisión, vinculación, cobro con QR, webhooks y devolución contra Mercado Pago | Manual, sobre el sistema publicado | No |
| Aceptación en dispositivos reales | Pago con el QR de cobro y escaneo del código de entrega, con celulares | Manual | No |
| Seguridad | Accesos no autorizados, firmas falsas y validación de archivos | Incluida en las pruebas de API | Sí |
| Rendimiento | Tiempo de respuesta del catálogo | A definir | Pendiente |
| Evaluación con usuarios | Que personas ajenas al desarrollo completen el circuito | Observación y cuestionario | Pendiente |

No se escribieron pruebas unitarias aisladas: casi toda la lógica está en transacciones SQL, y probarla sin una base real no comprobaría el bloqueo de filas ni las restricciones.

## Criterios de selección

Se priorizan los escenarios en los que un error implica perder dinero o entregar un artículo sin garantía. Para cada regla se prueba el camino válido y al menos un camino prohibido: quién no puede hacerlo, en qué estado no se puede y qué dato no se acepta. También se incluyen los reintentos y los casos fuera de orden que produce un sistema de pagos, como avisos repetidos, pagos dobles o pagos tardíos.

## Entornos

| Entorno | Componentes | Uso |
|---|---|---|
| Local de pruebas | PostgreSQL en Docker (puerto 5433), backend y frontend locales; Mercado Pago y Storage simulados | Pruebas automáticas. Se puede borrar sin riesgo |
| Publicado | Vercel, Supabase y entorno de pruebas de Mercado Pago | Pruebas manuales de la comisión y del escaneo |
| Dinero real | Cuentas reales de Mercado Pago, en operaciones puntuales de $ 100 | Verificar lo que el entorno de pruebas no permitió: la devolución y el cobro con QR (capítulo 04) |
| Dispositivos | Chrome en PC y dos celulares reales | Cámara, interfaz y flujo entre dos personas |

Las pruebas automáticas nunca se apuntan a la base de producción, porque limpian todos sus datos.

## Criterios de aceptación

- Todos los casos automáticos pasan y el recorrido de punta a punta termina sin errores de consola.
- Una acción prohibida responde con el código de error previsto y no modifica la base.
- Ningún caso de severidad alta queda abierto. Son de severidad alta los que afectan dinero, permisos o el estado de una operación.
- Cada requerimiento funcional tiene al menos un caso de prueba ejecutado.

## Casos de prueba

Referencias: `API` es una función de `test_flujo.py`, `E2E` es el recorrido de `flujo.mjs` y `Manual` es una verificación en el sistema publicado.

| Caso | Descripción | Resultado esperado | Requerimientos | Forma | Estado |
|---|---|---|---|---|---|
| CP-01 | Registrarse e ingresar | Se crea la cuenta y vuelve a la pantalla de origen; el correo no distingue mayúsculas | RF-01 | E2E; API `test_login_se_bloquea_temporalmente` | Automatizado |
| CP-02 | Cinco contraseñas incorrectas | Bloqueo con 429 y desbloqueo al pasar el plazo | RNF-03 | API `test_login_se_bloquea_temporalmente` | Automatizado |
| CP-03 | Datos inválidos | Contraseña demasiado larga, precio inválido e institución inexistente devuelven error del pedido | RF-01, RF-02 | API `test_validaciones_de_datos` | Automatizado |
| CP-04 | Publicar una venta con foto y colegio | La publicación aparece como publicada, con o sin la cuenta de Mercado Pago vinculada | RF-02, RN-17 | E2E | Automatizado |
| CP-05 | Precio según el tipo | La API y la restricción de la base rechazan combinaciones inválidas | RN-01, RN-13 | API `test_validaciones_de_datos` | Automatizado |
| CP-06 | Reglas de las fotos | Rechaza fotos ajenas, formatos no permitidos, rutas manipuladas y más de 5 | RN-14 | API `test_fotos_de_publicaciones` | Automatizado |
| CP-07 | Filtros del catálogo sin sesión | Devuelve solo lo que corresponde y no muestra lo reservado | RF-03, RN-16 | API `test_catalogo_filtros_y_baja`; E2E | Automatizado |
| CP-08 | Carga por bloques | Bloques sin repetidos ni faltantes; el scroll trae los bloques hasta los 80 artículos y después "Cargar más" trae el siguiente | RF-03 | API `test_catalogo_paginado`; E2E | Automatizado |
| CP-09 | Dar de baja | Solo el dueño, y nunca con una operación en curso | RF-04, RN-11 | API `test_catalogo_filtros_y_baja` | Automatizado |
| CP-10 | Reservar una venta | Operación `pendiente`, comisión del 5 % y artículo reservado | RF-05 | API `test_venta_completa` | Automatizado |
| CP-11 | Reservar algo ya reservado | La segunda reserva se rechaza | RN-03 | API `test_venta_completa` | Automatizado |
| CP-12 | Pagar la comisión | Solo el comprador obtiene el enlace, y es por la comisión; no se paga dos veces; la operación queda `confirmado` | RF-06 | API `test_venta_completa`; E2E | Automatizado |
| CP-13 | Aviso de pago falso o repetido | Firma inválida con 401; el repetido no cambia nada | RNF-07 | API `test_webhook_rechaza_firmas_falsas_y_es_idempotente` | Automatizado |
| CP-14 | Comisión pagada de una reserva ya cancelada | Se devuelve sola y queda `reembolsado` | RF-06, RF-09, RN-27 | API `test_pago_tardio_de_una_reserva_vencida_se_devuelve` | Automatizado |
| CP-15 | Pagar la comisión con cuentas de prueba, en el sistema publicado | La operación queda `confirmado` y Mercado Pago no ofrece pagar en efectivo | RF-06, RN-18 | Manual | Ejecutado el 02/12/2026 |
| CP-16 | Visibilidad del código de entrega | Solo lo ve quien recibe; en las ventas, recién con el contacto visto | RN-04 | API `test_venta_completa`, `test_venta_en_efectivo_sin_cuenta_vinculada`, `test_donacion_sin_pago`, `test_historial_trae_datos_del_articulo`; E2E | Automatizado |
| CP-17 | Escanear el código de entrega | Solo quien dona; el artículo queda entregado | RF-07, RN-05, RN-06 | API `test_donacion_sin_pago`; E2E | Automatizado |
| CP-18 | Escaneo con la cámara | Un celular lee el código del otro y confirma la entrega | RF-07, RNF-09 | Manual | Ejecutado el 09/11/2026 con una venta, en el circuito anterior; la lectura con la cámara no cambió |
| CP-19 | Actualización de la pantalla | Aparece el cierre de la operación sin recargar, al pagar el QR de cobro o al escanear la entrega | RF-07, RF-15 | E2E; Manual en dos celulares | E2E automatizado; manual hecho |
| CP-20 | Datos de contacto | Solo las partes, y en las ventas recién cuando el comprador pide verlos, con la comisión pagada | RF-08, RN-10 | API `test_venta_completa`, `test_donacion_sin_pago`; E2E | Automatizado |
| CP-21 | Cancelar después de ver el contacto | Si cancela el comprador, la pierde y no puede reclamar; si cancela el vendedor, no se devuelve sola y el comprador la puede pedir durante 48 horas | RF-09, RF-18, RN-08, RN-23 | API `test_cancelar_despues_de_ver_el_contacto`; E2E | Automatizado |
| CP-22 | Cancelar, reclamar o extender una venta ya cobrada | Se rechaza | RN-07 | API `test_venta_completa` | Automatizado |
| CP-23 | Devolución contra Mercado Pago | La misma llamada del backend devuelve el pago | RF-09 | Manual con dinero real (capítulo 04) | Ejecutado el 03/11/2026 |
| CP-24 | Vencimientos | Respeta los plazos de 24 horas, 7 y 4 días; con el contacto sin ver devuelve la comisión; con el contacto visto no la devuelve y deja el artículo en pausa; espera si hay un código reciente; solo el cron puede ejecutarlo | RF-10, RN-09, RN-26 | API `test_vencimientos` | Automatizado |
| CP-25 | Donación completa | Sin pago ni comisión, con código de entrega y contacto desde la reserva | RF-05, RF-07, RN-06 | API `test_donacion_sin_pago`; E2E | Automatizado |
| CP-26 | Tope de donaciones | La cuarta se rechaza y cancelar libera un lugar; las ventas no tienen tope | RN-12 | API `test_tope_de_donaciones_pendientes` | Automatizado |
| CP-27 | Historial | Muestra los datos del artículo y oculta el código de entrega a quien dona | RF-11 | API `test_historial_trae_datos_del_articulo` | Automatizado |
| CP-28 | Gestionar instituciones | Solo el administrador; no se borra una con publicaciones | RF-12 | API `test_catalogo_filtros_y_baja`, `test_validaciones_de_datos` | Automatizado |
| CP-29 | Colegios a pedido | Aceptar, duplicado, rechazar, elegir otro y baja mientras espera | RF-13, RN-15 | API `test_colegios_a_pedido`; E2E | Automatizado |
| CP-30 | Control de acceso | Sin sesión 401, sin permiso 403; origen ajeno bloqueado; sesión vencida lleva a ingresar | RNF-02, RNF-04, RN-16 | API `test_fotos_de_publicaciones`, `test_cors_permite_solo_el_frontend`; E2E | Automatizado |
| CP-31 | Sin desplazamiento horizontal | No hay desborde en celular, tablet ni PC | RNF-08 | E2E; capturas | Automatizado en 390 px; revisado con capturas en 820 y 1440 px |
| CP-32 | Comprar el artículo propio | Se rechaza | RN-02 | API | Pendiente |
| CP-33 | Dos reservas simultáneas | Solo una se concreta | RN-03, RNF-06 | API, con dos pedidos en paralelo | Pendiente |
| CP-34 | Error interno | La respuesta no contiene detalles técnicos | RNF-05 | API | Pendiente |
| CP-35 | Tiempo de respuesta del catálogo | Menos de 3 segundos con 100 publicaciones | RNF-10 | Medición sobre el sistema publicado | Pendiente |
| CP-36 | Prueba con usuarios | Personas ajenas al desarrollo completan una compra y una donación | OE-8 | Manual | Pendiente |
| CP-37 | Cuenta desde la bienvenida | "Registrarse" y "Ya tengo cuenta" abren la pestaña que corresponde; "atrás" y "Volver al inicio" vuelven al buscador sin perder la ubicación; al terminar se llega al catálogo con esa ubicación; con reducción de movimiento el cambio es directo | RF-01, RN-16 | E2E | Ejecutado el 01/12/2026 en celular, tablet y PC; falta sumarlo a `flujo.mjs` |
| CP-38 | Vincular la cuenta | Solo termina el pedido quien lo empezó, el pedido no se puede falsificar y las credenciales quedan cifradas | RF-14, RNF-12 | API `test_vincular_la_cuenta`; E2E | Automatizado |
| CP-39 | Vincular una cuenta real en modo de prueba | Se rechaza | R-02 | API `test_en_prueba_no_se_vinculan_cuentas_reales` | Automatizado |
| CP-40 | Venta en efectivo con un vendedor sin cuenta vinculada | Se reserva y se paga la comisión; el vendedor escanea el código del comprador y la venta queda `concretado`; antes de ver el contacto el código no sirve | RF-07, RN-05, RN-06, RN-17, RN-20 | API `test_venta_en_efectivo_sin_cuenta_vinculada` | Automatizado |
| CP-41 | Credencial del vendedor por vencer | Se renueva sola y se guarda la nueva | RF-14 | API `test_el_token_del_vendedor_se_renueva_antes_de_vencer` | Automatizado |
| CP-42 | Cobrar una venta con QR | Solo el vendedor genera el código, con el contacto visto y por el precio completo; pedirlo de nuevo devuelve el mismo; al pagarse, la venta queda `concretado` | RF-15, RN-19, RN-20 | API `test_venta_completa`; E2E | Automatizado |
| CP-43 | Código de cobro vencido | Se genera otro, salvo que el anterior se haya pagado sin que llegara el aviso: en ese caso se cierra la venta | RF-15, RN-19 | API `test_qr_vencido_se_genera_de_nuevo_salvo_que_ya_se_haya_pagado` | Automatizado |
| CP-44 | Pago de otra operación o por otro monto | No cierra la venta | RN-20, RNF-07 | API `test_el_cobro_tiene_que_ser_de_esa_operacion_y_por_ese_monto` | Automatizado |
| CP-45 | Cancelar con un código de cobro a la vista | Se anula el código; si lo están pagando, la cancelación se rechaza y no cambia nada | RF-09, RN-26 | API `test_no_se_cancela_con_un_pago_de_qr_en_curso` | Automatizado |
| CP-46 | Extender el plazo | Suma 7 días, una sola vez | RF-16, RN-21 | API `test_extender_una_sola_vez`; E2E | Automatizado |
| CP-47 | Avisar que el comprador no fue | Solo el vendedor; el artículo vuelve al catálogo y el comprador puede reclamar durante 48 horas | RF-17, RN-22, RN-23 | API `test_no_vino_y_reclamo_dentro_de_las_48_horas` | Automatizado |
| CP-48 | Reclamo que el vendedor confirma | Se devuelve la comisión, suma una venta fallida, el artículo queda en pausa y el dueño lo vuelve a publicar | RF-18, RF-19, RN-24, RN-25, RN-29 | API `test_reclamo_que_el_vendedor_confirma` | Automatizado |
| CP-49 | Reclamo que el vendedor niega | Le llega al administrador con los antecedentes de las partes; puede devolver o rechazar, pero no en su propia operación | RF-18, RN-24, RN-30 | API `test_reclamo_que_niega_el_vendedor`; E2E | Automatizado |
| CP-50 | Pagar dos veces la comisión | Se devuelve el segundo pago y un aviso repetido no devuelve el primero | RF-06, RN-27 | API `test_pagar_dos_veces_la_comision_devuelve_la_segunda` | Automatizado |
| CP-51 | Cobro real en el sistema publicado | Se vincula una cuenta real, se paga el QR de $ 100 con otra cuenta y la venta se cierra sola | RF-14, RF-15 | Manual con dinero real (capítulo 04) | Ejecutado el 02/12/2026 |
| CP-52 | Cobro con un vendedor de prueba vinculado, en el sistema publicado | Se genera el código | RF-15 | Manual | **Falló** el 02/12/2026: Mercado Pago no creó la orden, por una causa sin confirmar (R-02, capítulo 04) |
| CP-53 | Ver el contacto | Solo el comprador, con la comisión pagada; fija 7 días y tocarlo otra vez no alarga el plazo; antes no se puede cobrar, extender ni reclamar | RF-08, RN-10 | API `test_venta_completa`; E2E | Automatizado |
| CP-54 | Arrepentirse antes de ver el contacto | Se devuelve la comisión, el artículo vuelve al catálogo y ese comprador no lo puede volver a reservar; si Mercado Pago la rechaza, no cambia nada | RF-09, RN-08, RN-28 | API `test_cancelar_antes_de_ver_el_contacto_devuelve_la_comision` | Automatizado |
| CP-55 | El vendedor cancela antes de que se vea el contacto | Se devuelve la comisión y no suma una venta fallida | RF-09, RN-08, RN-29 | API `test_cancelar_antes_de_ver_el_contacto_devuelve_la_comision` | Automatizado |
| CP-56 | Pedir la comisión porque canceló el vendedor | Se devuelve en el momento y suma una venta fallida; ese motivo no sirve si el vendedor no canceló | RF-18, RN-24, RN-29 | API `test_cancelar_despues_de_ver_el_contacto` | Automatizado |
| CP-57 | Reclamar que no era lo publicado | Exige una foto, y que la haya subido quien reclama | RF-18, RN-23 | API `test_reclamar_que_no_era_lo_publicado_exige_una_foto_propia`; E2E | Automatizado |
| CP-58 | Reclamo sin respuesta en 48 horas | Se devuelve una sola vez y suma una venta fallida; si Mercado Pago la rechaza, se reintenta | RF-10, RN-24 | API `test_reclamo_sin_respuesta_se_devuelve_solo` | Automatizado |
| CP-59 | Cobrar en efectivo con un código de cobro a la vista | Se anula el código; si lo están pagando, la entrega se rechaza | RF-07, RN-26 | API `test_no_se_cobra_dos_veces_en_efectivo_y_con_qr` | Automatizado |
| CP-60 | Reputación del vendedor | La publicación muestra las ventas concretadas y las fallidas | RF-20, RN-29 | API `test_venta_completa`, `test_cancelar_despues_de_ver_el_contacto`; E2E | Automatizado |

La última ejecución fue el 03/12/2026, con las reglas de la decisión 005: pasaron las 31 pruebas de API y el recorrido de punta a punta, sin errores de consola. Los casos manuales del 02/12/2026 son anteriores a esas reglas. Las llamadas a Mercado Pago no cambiaron.

## Matriz de trazabilidad

| Requerimiento | Caso de uso | Diseño | Implementación | Pruebas |
|---|---|---|---|---|
| RF-01 | CU-01, CU-02 | Autenticación JWT | `usuario_router`, `security.py`, `Cuenta.tsx`, `Bienvenida.tsx` | CP-01, CP-02, CP-03, CP-37 |
| RF-02 | CU-04 | Publicación con discriminador de tipo (figura 2.1) | `publicacion_router`, `fotos.py`, `Publicar.tsx` | CP-03, CP-04, CP-05, CP-06 |
| RF-03 | CU-03 | Catálogo paginado | `publicacion_router`, `Catalogo.tsx`, `ubicacion.tsx` | CP-07, CP-08 |
| RF-04 | CU-06 | Estados de la publicación (figura 7.3) | `publicacion_router`, `MisPublicaciones.tsx` | CP-09 |
| RF-05 | CU-07 | Reserva con bloqueo de fila | `transaccion_router`, `Detalle.tsx` | CP-10, CP-11, CP-25 |
| RF-06 | CU-08 | Gateway de pagos y webhook (figura 3.2) | `pagos.py`, `pago_router`, `Transaccion.tsx` | CP-12, CP-14, CP-15, CP-50 |
| RF-07 | CU-10, CU-11 | Máquina de estados y código de entrega (figura 2.2) | `transaccion_router`, `Transaccion.tsx`, `Escanear.tsx` | CP-17, CP-18, CP-19, CP-25, CP-40, CP-59 |
| RF-08 | CU-09 | Control de acceso por estado y `contacto_visto_en` (figura 2.2) | `transaccion_router`, `Transaccion.tsx` | CP-20, CP-53 |
| RF-09 | CU-12, CU-24, CU-25 | Primero Mercado Pago, después la base (figura 3.4) | `transaccion_router`, `pagos.py` | CP-14, CP-21, CP-23, CP-45, CP-54, CP-55 |
| RF-10 | CU-14 | Tarea programada (figura 2.2) | `transaccion_router`, `vercel.json` | CP-24, CP-58 |
| RF-11 | CU-13 | Historial con datos del artículo | `transaccion_router`, `Transacciones.tsx` | CP-27 |
| RF-12 | CU-15 | Rol de administrador | `institucion_router` | CP-28 |
| RF-13 | CU-05, CU-16 | Solicitudes y estados de espera (figura 7.3) | `institucion_router`, `publicacion_router`, `Solicitudes.tsx` | CP-29 |
| RF-14 | CU-17 | OAuth y credencial cifrada (figura 3.1) | `cobro_router`, `cuentas.py`, `pagos.py`, `Cobros.tsx` | CP-38, CP-39, CP-41, CP-51 |
| RF-15 | CU-18 | Código de cobro y webhook (figura 3.3) | `transaccion_router`, `pago_router`, `pagos.py`, `Transaccion.tsx` | CP-19, CP-42, CP-43, CP-44, CP-51, CP-52 |
| RF-16 | CU-19 | Plazo guardado en la operación (figura 2.1) | `transaccion_router`, `Transaccion.tsx` | CP-46 |
| RF-17 | CU-20, CU-25 | Estado `no_vino` (figura 2.2) | `transaccion_router`, `Transaccion.tsx` | CP-47 |
| RF-18 | CU-21 a CU-25 | Estado `en_reclamo` y tabla de reclamos (figuras 2.1 y 2.2) | `transaccion_router`, `reclamo_router`, `Transaccion.tsx`, `Reclamos.tsx` | CP-21, CP-47, CP-48, CP-49, CP-56, CP-57 |
| RF-19 | CU-06 | Estado `pausada` (figura 7.3) | `publicacion_router`, `MisPublicaciones.tsx` | CP-48 |
| RF-20 | CU-03 | Cuenta de operaciones y reclamos (figura 2.1) | `publicacion_router`, `Detalle.tsx` | CP-60 |

## Pendientes antes del cierre

CP-53 a CP-60 se probaron en la base local. El 03/12/2026 se repitieron CP-40, CP-53 y CP-60 en el sistema publicado, con cuentas de prueba y cámara simulada. Las devoluciones no se pueden repetir ahí: el entorno de pruebas de Mercado Pago las rechaza. CP-52 no impide operar con cuentas reales (CP-51), pero en el sistema publicado solo se pueden vincular cuentas de prueba, así que para mostrar un cobro hay que habilitar las reales en ese momento. Los casos CP-32 a CP-34 son pruebas automáticas chicas para agregar, y CP-37 se tiene que sumar al recorrido de `flujo.mjs`. CP-35 necesita definir la meta con el director. CP-36 es la validación con usuarios: conviene decidir su alcance pronto, porque depende de otras personas.
