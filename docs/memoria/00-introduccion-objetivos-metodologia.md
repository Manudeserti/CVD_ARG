# 00 · Introducción, objetivos y metodología

## Introducción

### Contexto

Con cada ciclo lectivo, las familias compran nuevos artículos escolares. Los uniformes dejan de servir a medida que los estudiantes crecen. Lo mismo sucede con libros y ciertos útiles, al pasar de año o de institución. Muchos de esos artículos se dejan de usar en buen estado.

Ese recambio representa un gasto considerable para las familias. Según un relevamiento de la consultora Focus Market, a comienzos de 2026 un guardapolvo costaba en promedio $37.849. Un conjunto básico para el nivel primario, con guardapolvo, mochila, cartuchera y útiles, costaba $118.863, un 12% más que el año anterior (Di Pace, 2026).

Además, en el caso de la ropa, existe un costo ambiental. A nivel mundial, la cantidad de veces que se usa una prenda antes de descartarla disminuyó un 36% en quince años. Menos del 1% del material con el que se produce la ropa se recicla para fabricar ropa nueva (Ellen MacArthur Foundation, 2017). La economía circular propone mantener los productos en uso el mayor tiempo posible, y la reutilización es una de sus formas más directas (ver el capítulo 09).

Parte de los artículos escolares ya circula de segunda mano, pero de manera informal: por el boca a boca, grupos de WhatsApp, Facebook Marketplace o ferias.

### Motivación

La necesidad de una herramienta de este tipo surge de una encuesta dirigida a padres y adultos con familiares en edad escolar, que reunió 383 respuestas. El 85,5% ya compra, vende o dona artículos escolares de segunda mano, principalmente por el boca a boca (66,1%), en grupos de WhatsApp (50,6%) o en Facebook Marketplace (43,2%). Los encuestados también indicaron qué esperan de una plataforma para hacerlo: el 89,1% considera muy importante poder filtrar lo que busca, y el 91,6%, contar con un módulo de donaciones.

Se espera que un canal específico para estos intercambios reduzca el gasto de las familias al comienzo de cada ciclo lectivo, dé salida a artículos que hoy quedan guardados o se descartan y facilite que las donaciones lleguen a quien las necesita, con el talle adecuado. Cada artículo que vuelve a usarse extiende su vida útil, que es lo que propone la economía circular.

### Problema a resolver

La informalidad tiene costos concretos. Según la misma encuesta, el 44,8% sufrió cancelaciones del encuentro y el 38,4% pierde tiempo leyendo mensajes o publicaciones que no están relacionadas con lo que busca. A esto se suma el riesgo de la operación: quien paga antes de recibir el artículo no tiene ninguna garantía, y quien entrega antes de cobrar tampoco. Las donaciones, por su parte, se concentran en ferias masivas o quedan limitadas al círculo cercano, sin posibilidad de elegir el talle.

En Argentina existen plataformas que conectan a familias de un mismo colegio para vender o regalar artículos escolares, pero no intervienen en el pago ni en la entrega (ver el estado del arte, en el capítulo 09).

En síntesis, no se encontró un canal que concentre la compra, venta y donación de artículos escolares usados, permita encontrarlos por institución y talle, y reduzca los riesgos de una operación entre desconocidos.

### Alcance y delimitaciones

El trabajo comprende el desarrollo de un prototipo académico de plataforma web responsiva, con alcance geográfico nacional, que incluye:

- Catálogo con filtros por provincia, ciudad, institución, tipo de artículo y talle en caso de que corresponda.
- Publicaciones tanto de venta como de donación.
- Reserva de artículos, que en las ventas requiere el pago anticipado de una comisión.
- Pago del precio en el encuentro, mediante un código QR o en efectivo.
- Validación presencial de la entrega, tanto en ventas como en donaciones.
- Intercambio de los datos de contacto entre las partes de cada operación.

De las funcionalidades que el protocolo marca como opcionales, el alcance incluye el alta de instituciones a pedido de los usuarios, los reclamos de la comisión y una reputación simple del vendedor. Excluye las alertas automáticas, el panel de administración completo y la calificación de usuarios con estrellas o comentarios.

Respecto del protocolo, el alcance cambió en dos puntos. Primero, la plataforma ya no retiene el pago hasta confirmar la entrega: cobra una comisión por adelantado y el precio se paga en el encuentro, ya que custodiar dinero de terceros implica exigencias regulatorias que exceden un prototipo académico (capítulo 04; decisión [004](../decisiones/004-comision-por-adelantado.md)). Segundo, el protocolo excluía los pagos por fuera de las billeteras virtuales; ahora el precio también puede pagarse en efectivo, y la entrega se confirma con un código QR de entrega (decisión [005](../decisiones/005-rediseno-de-la-comision.md)).

Queda fuera del alcance el envío por correo, ya que el modelo se basa en el encuentro presencial entre las partes.

## Objetivos

### Objetivo general

Desarrollar una plataforma web que centralice la compra, venta y donación de artículos y uniformes escolares de segunda mano y reduzca los riesgos de las operaciones entre desconocidos, mediante la reserva con comisión anticipada y la validación presencial de la entrega, con el fin de fomentar la economía circular en el ámbito escolar.

### Objetivos específicos

| Código | Objetivo específico | Cómo se verifica |
|---|---|---|
| OE-1 | Relevar la necesidad de los usuarios y especificar los requerimientos del sistema | Encuesta analizada; requerimientos y casos de uso aprobados por el director |
| OE-2 | Diseñar la arquitectura, el modelo de datos y la interfaz de la plataforma | Diseño documentado y coherente con los requerimientos |
| OE-3 | Implementar un catálogo que permita encontrar artículos por ubicación, institución, tipo de artículo y talle | Casos de prueba del catálogo aprobados |
| OE-4 | Implementar la publicación de artículos en venta y en donación | Casos de prueba de publicaciones aprobados |
| OE-5 | Integrar una pasarela de pago que permita cobrar la comisión de cada reserva, devolverla cuando el vendedor no cumple y acreditar el precio en la cuenta del vendedor | Comisión, devolución y cobro verificados en la pasarela de pago |
| OE-6 | Implementar la validación presencial de la entrega mediante códigos QR | Cobro verificado con un pago real y escaneo verificado con celulares reales |
| OE-7 | Facilitar el contacto entre las partes de cada operación | Casos de prueba de contacto aprobados |
| OE-8 | Desplegar la plataforma y validarla frente a los requerimientos | Plan de pruebas ejecutado sobre el sistema publicado |

## Metodología

### Relevamiento

El relevamiento partió de una encuesta en línea dirigida a padres y adultos con familiares en edad escolar, iniciada el 30 de julio de 2026 y difundida por redes sociales y grupos de WhatsApp y Facebook. La encuesta, compuesta por preguntas de opción múltiple, reunió 383 respuestas; se trata de una muestra no probabilística, por lo que sus resultados describen a quienes respondieron y no a toda la población. Esos resultados se usaron en el análisis de factibilidad del protocolo y en la definición del alcance y los requerimientos (capítulo 01).

### Desarrollo

El proyecto se desarrolló de manera individual, con un proceso iterativo e incremental. El trabajo se organizó en las siguientes iteraciones, cada una de las cuales terminó con un incremento ejecutable del sistema y su documentación:

| Iteración | Contenido |
|---|---|
| Base (agosto de 2026) | Backend inicial: autenticación, publicaciones, transacciones y liberación por QR |
| Sprint A | Seguridad de la retención de fondos, catálogo con filtros, modelo de datos y requerimientos |
| Sprint B | Integración con Mercado Pago y despliegue del backend |
| Sprint C | Frontend responsive, fotos, colegios a pedido y despliegue del frontend |
| Sprint D | Plan de pruebas, correcciones, reemplazo de la retención por la comisión por adelantado, manuales y memoria |

El trabajo se interrumpió entre el 22/08 y el 01/11/2026 por la dedicación del autor a otro proyecto; el diagrama de Gantt (anexo X) refleja ese período.

Las decisiones de diseño relevantes se registraron con sus alternativas y su justificación (anexo X). El código se versionó con Git: cada cambio se desarrolló en una rama propia y se integró a la rama principal una vez verificado. Las horas se registraron por actividad (anexo X).

### Uso de inteligencia artificial

Se utilizaron asistentes de inteligencia artificial en el desarrollo y en la documentación, según el grado y las etapas que se detallan en el anexo X, conforme a lo requerido por el director. A partir de noviembre de 2026 la IA generó el código, mientras que el autor definió el alcance de cada cambio, revisó cada propuesta, aprobó los cambios y verificó los resultados.

### Validación

La validación se organizó en tres niveles: pruebas automáticas de la API sobre una base de datos PostgreSQL, un recorrido automático de punta a punta en el navegador y pruebas manuales sobre el sistema publicado, con dispositivos móviles reales. La comisión se probó en el entorno de pruebas de la pasarela de pago. La estrategia, los criterios de aceptación y la trazabilidad con los requerimientos se presentan en el capítulo 08.

## Referencias

Di Pace, D. (2026, 4 de febrero). *Canasta escolar 2026: aumento hasta 15% interanual*. Focus Market. https://focusmarket.com.ar/blog/canasta-escolar-2026-aumento-hasta-15-interanual/

Ellen MacArthur Foundation. (2017). *A new textiles economy: Redesigning fashion's future*. https://www.ellenmacarthurfoundation.org/publications/a-new-textiles-economy-redesigning-fashions-future
