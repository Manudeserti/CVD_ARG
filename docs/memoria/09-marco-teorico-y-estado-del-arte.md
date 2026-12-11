# 09 · Marco teórico y estado del arte

> Borrador para reescribir con la voz del autor. En el informe final va después de los objetivos (cap. 00), como pide la estructura de la cátedra. Cada afirmación sobre una fuente sale de la lista de lectura (`docs/fuentes/fuentes-marco-teorico.html`): el autor tiene que confirmarla con lo que leyó y borrar lo que no coincida. Todas las citas son paráfrasis; si se agrega una cita textual, lleva número de página.

## Marco teórico

Se presentan los conceptos que sostienen las decisiones del trabajo y, en cada caso, dónde se aplican.

### Economía circular y reutilización

La industria textil produce mucho y aprovecha poco lo que produce. Según la Ellen MacArthur Foundation (2017), menos del 1 % de la ropa usada se recicla para hacer ropa nueva, y la forma más directa de reducir el desperdicio es mantener las prendas en uso durante más tiempo. Los uniformes y guardapolvos son un caso claro: se dejan de usar por el crecimiento del alumno, no por el desgaste de la prenda.

Kirchherr et al. (2017) analizaron 114 definiciones de economía circular y encontraron que la mayoría la describe como una combinación de reducir, reutilizar, reciclar y recuperar, en ese orden de preferencia. 

CVD trabaja en la reutilización: un artículo pasa de una familia a otra sin cambios. Es el fundamento del objetivo general, del módulo de donaciones y de la venta de segunda mano (OE-4).

### Información asimétrica en la venta de artículos usados

Akerlof (1970) estudió el mercado de autos usados: el vendedor conoce el estado real del artículo y el comprador no. Como el comprador no puede distinguir uno bueno de uno malo, paga un precio promedio, y eso desalienta a quien tiene algo en buen estado. El resultado es un mercado de menor tamaño y de menor calidad que el que podría existir.

La venta de ropa escolar usada presenta la misma asimetría: una foto no muestra una mancha o un cierre roto. Por eso, en CVD el comprador revisa el artículo en el encuentro, y solo lo paga si el artículo  era como en la foto. De lo contrario, puede reclamar la comisión con una foto como prueba (RF-18, CU-21).

### Confianza en mercados entre desconocidos

Pavlou y Gefen (2004) explican que en un mercado online el comprador no confía tanto en el vendedor como en las reglas de la plataforma. Estudian tres mecanismos: la reputación de los vendedores, la custodia del pago por un tercero y las garantías de pago. Resnick y Zeckhauser (2002), con datos de eBay, muestran que la gente le compra a desconocidos cuando hay un sistema de reputación, aunque sea simple.

La custodia del pago no siempre es la mejor opción. Hu et al. (2004) estudiaron en qué casos un servicio de custodia resulta conveniente para el comprador. Por su costo, en las subastas en línea que analizaron se usaba muy poco.

El protocolo de este trabajo preveía que la plataforma custodiara el pago. Se abandonó por motivos legales (cap. 04 y decisión 004), por lo que CVD no cuenta con uno de los tres mecanismos mencionados. Esa ausencia se compensa con otras dos medidas: el comprador paga solo con el artículo a la vista, y cada vendedor tiene una reputación simple calculada con sus operaciones (RN-29).

### Desintermediación: operaciones cerradas fuera de la plataforma

Una plataforma que cobra una comisión por cada venta corre el riesgo de que las partes se pongan en contacto y cierren la operación por fuera, para no pagarla. Hagiu y Wright (2024) llaman a este comportamiento *marketplace leakage* y analizan qué puede hacer la plataforma: limitar la comunicación entre las partes, cobrar por presentarlas en lugar de cobrar por la venta, o dar servicios que hagan conveniente quedarse. Gu y Zhu (2021) lo midieron en un mercado de trabajos freelance: cuando las partes confían más entre sí, más operaciones se hacen por fuera.

Este fenómeno es el fundamento del cobro de CVD. La comisión se paga antes de que las partes vean el contacto del otro (RN-10), o sea, la plataforma cobra por presentar a comprador y vendedor. Una vez visto el contacto, las partes podrían ponerse de acuerdo para pedir la devolución; las reglas de la decisión 005 hacen que no convenga, pero no lo impiden. Queda registrado como límite conocido.

### Resolución de disputas en línea

Katsh y Rule (2016) describen la resolución de disputas en línea (*online dispute resolution*): procedimientos que resuelven los conflictos dentro de la propia plataforma, sin llegar a la justicia. Funcionan por etapas: primero intentan que las partes se pongan de acuerdo, y si no lo logran decide un tercero.

Los reclamos de la comisión de CVD siguen ese esquema: el comprador reclama, el vendedor responde en 48 horas y, si lo niega, decide un administrador que no es parte de la operación (RF-18, RN-24, CU-21 a CU-23).

### Pagos en línea: pasarela, autorización y avisos firmados

CVD no procesa pagos: usa la pasarela de Mercado Pago. Intervienen tres conceptos:

- **Autorización delegada (OAuth 2.0).** La norma RFC 6749 (Hardt, 2012) define cómo una aplicación obtiene permiso para actuar sobre la cuenta de un usuario sin conocer su contraseña. En el flujo de código de autorización, el usuario aprueba el permiso en el sitio del proveedor, y el parámetro `state` impide que un tercero inyecte su propia autorización. Mercado Pago aplica este flujo para que una plataforma cobre en la cuenta de un vendedor, con un permiso que vence a los 180 días (Mercado Pago, s. f.-d). En CVD se usa para que el vendedor cobre con QR en su propia cuenta (RF-14, CU-17).
- **Avisos firmados.** Mercado Pago avisa cada pago con una notificación (*webhook*) firmada con HMAC-SHA256 (Mercado Pago, s. f.-a). Un HMAC es un código que solo puede generar quien conoce la clave secreta (Krawczyk et al., 1997), así que un aviso con firma inválida se rechaza. Ademas, CVD verifica la transaccion en Mercado Pago antes de tomarla como valida (RNF-07).  
- **Idempotencia.** Una operación es idempotente si repetirla tiene el mismo efecto que hacerla una vez (Fielding et al., 2022). Mercado Pago reintenta los avisos, así que el mismo pago puede llegar dos veces. El backend procesa cada aviso como idempotente. Las devoluciones, llevan una clave para que no se dupliquen (cap. 03 y 07, CP-13).

La comisión se cobra con Checkout Pro (Mercado Pago, s. f.-b). El precio, con un código QR generado para cada venta (Mercado Pago, s. f.-c).

### Validación presencial con código QR

En CVD, la operación se confirma en el encuentro, con las dos partes presentes. Para eso se necesita un mecanismo que pueda leerse con la cámara de un celular, sin hardware adicional. El código QR cumple esa condición. Es una simbología de código de barras de dos dimensiones definida por la norma ISO/IEC 18004 (International Organization for Standardization & International Electrotechnical Commission, 2024). Incluye corrección de errores, por lo que puede leerse aunque esté parcialmente dañado o mal iluminado. En Argentina, además, el Banco Central impulsó los pagos con QR interoperables dentro del programa Transferencias 3.0 (Banco Central de la República Argentina, 2020).

CVD usa dos códigos: el de cobro, de Mercado Pago, que cierra la venta al pagarse (RF-15, CU-18), y el de entrega, propio, que se escanea en las donaciones y en las ventas en efectivo (RF-07, CU-11). Es la base del objetivo OE-6.

### Arquitectura de la API y sesiones

Fielding (2000) definió el estilo REST como un conjunto de restricciones para sistemas en red. Las que aplica CVD son la separación entre cliente y servidor, que permite desarrollar y publicar el frontend y el backend por separado, y la comunicación sin estado: cada pedido lleva todo lo necesario para atenderlo, y el servidor no guarda sesiones.

Para cumplir esa restricción, la sesión del usuario viaja en un JSON Web Token (JWT): un conjunto de datos firmado, con el usuario (`sub`) y el vencimiento (`exp`) (Jones et al., 2015). El servidor verifica la firma en cada pedido sin consultar una tabla de sesiones.

La arquitectura de CVD (cap. 07) aplica estas dos ideas: la sesión es un JWT que vence a las 2 horas (RNF-02), y la prueba CP-30 verifica que una sesión vencida obliga a loguearse nuevamente.

### Seguridad de la aplicación

El OWASP Top 10 (OWASP Foundation, 2025) lista los riesgos más frecuentes de las aplicaciones web. El primero es la falla en el control de acceso: que un usuario pueda ver o modificar lo que no le corresponde. Para las contraseñas, OWASP recomienda guardar solo un hash lento con sal, como bcrypt (OWASP Foundation, s. f.). Los datos que sí hay que poder leer, como las credenciales de cobro de los vendedores, se cifran con una clave que no está en la base; PostgreSQL lo permite con la extensión pgcrypto (PostgreSQL Global Development Group, s. f.).

La tabla de amenazas del cap. 07 parte de esta lista. El control de acceso se exige en RNF-04 y se prueba en CP-30; las contraseñas se guardan con bcrypt, y las credenciales de cobro de los vendedores, cifradas (RNF-12).

### Metodología de desarrollo y de pruebas

El trabajo se desarrolló en iteraciones cortas, cada una con un producto ejecutable (cap. 00). Larman (2003) presenta el desarrollo iterativo y el proceso unificado: el sistema crece por incrementos que se prueban al final de cada iteración, y los requerimientos se ajustan con lo aprendido. Es lo que pasó con el cobro. El cual cambió dos veces durante el desarrollo (decisiones 004 y 005). Los requerimientos, casos de uso y diagramas siguen la notación de Larman.

Para el diseño de los casos de prueba, Myers et al. (2011) proponen dividir los datos de entrada en clases de equivalencia y probar los valores límite. El plan de pruebas aplica esa idea para cada regla. Hay al menos un camino válido y uno prohibido (cap. 08).

## Estado del arte

Se revisaron plataformas de compra, venta y donación de segunda mano, priorizando las escolares y las que resuelven el pago en un encuentro presencial. La comparación sigue las columnas que propone el Instructivo (7.5), más el alcance y cómo protege el pago cada plataforma. Los datos se consultaron entre el 18/11 y el 10/12/2026. La tecnología sale de lo que publica cada empresa y, si no publica nada, de los encabezados y el código de su sitio (inspección del 10/12/2026). Ninguna de las plataformas revisadas publica su metodología de desarrollo, por eso esa columna dice "No publicada".

| Plataforma | Alcance | Tecnología | Metodología | Cómo protege el pago | Limitación frente a CVD |
|---|---|---|---|---|---|
| Colmena Escolar | Argentina. Libros, uniformes y útiles entre familias del mismo colegio; también se regala | Sitio web en PHP | No publicada | No interviene: las partes acuerdan el pago y la entrega. Es gratis, sin comisiones, y pide donaciones para sostenerse | No cobra ni confirma la operación |
| SCOOL | España. Uniformes de colegios y clubes, filtrados por colegio y localidad | App móvil; sitio en WordPress | No publicada | No interviene: solo conecta a las familias | No gestiona el pago. No opera en Argentina |
| Uniformerly | Reino Unido. Compra, venta y regalo de uniformes dentro de cada colegio, sin comisiones | Sitio en WordPress con WooCommerce | No publicada | No verificado | No opera en Argentina |
| Schooly | Irlanda. Compra, venta y regalo de uniformes, libros y equipo en la comunidad escolar | Aplicación solo para iPhone; tecnología no publicada | No publicada | No verificado | No opera en Argentina |
| Mercado Libre | Argentina. Catálogo general | Microservicios en Go y Java sobre una plataforma propia (Fury) | No publicada | Compra Protegida: devuelve el dinero si el producto no llega o es distinto (28 días para reclamar). No cubre pagos con QR | Protege con un reclamo posterior, no en la entrega. No se organiza por colegio ni tiene donaciones |
| Vinted | Ropa usada con envío | Backend en Ruby on Rails; frontend en React (Next.js) | No publicada | Retiene el dinero hasta que el comprador recibe el pedido y confirma que está todo bien; hay 2 días para reclamar. Cobra al comprador una tarifa obligatoria, en general del 5 % más USD 0,70, que cubre esa protección | Retiene fondos de terceros, que CVD descartó. Solo envíos. No es escolar |
| Wallapop | España. Segunda mano general | Sitio en Next.js; microservicios en Kotlin y Java (según sus avisos de empleo) | No publicada | Retiene el dinero en los envíos hasta que el comprador confirma que está todo bien. En persona se paga con el monedero de la aplicación: el comprador muestra un QR y el vendedor lo escanea | No es escolar ni tiene donaciones |
| Grupos de WhatsApp y Facebook Marketplace | Informal | No aplica: redes de uso general | No aplica | Ninguna: se paga en mano o por transferencia | Sin filtros, sin garantías. Después del boca a boca, es lo que más se usa según la encuesta: WhatsApp (50,6 %) y Marketplace (43,2 %) (cap. 00) |

Fuentes: Colmena Escolar (s. f.), SCOOL (s. f.), Uniformerly (s. f.), Nolan (2020), Mercado Libre (s. f.-a, s. f.-b), The Go Authors (s. f.), Vinted (s. f.-a, s. f.-b, 2022) y Wallapop (s. f.-a, s. f.-b, s. f.-c). Los datos se verificaron en los sitios el 10/12/2026.

**Diferencial.** Ninguna pieza de CVD es exclusiva: hay plataformas que filtran por colegio (Colmena Escolar, SCOOL), que permiten regalar (Colmena Escolar, Uniformerly, Schooly), que cobran con QR en persona (Wallapop) y que le cobran al comprador una tarifa por la protección (Vinted). La tarifa de Vinted se parece a la comisión de CVD, pero Vinted la cobra junto con el precio y retiene el dinero hasta que el comprador confirma la recepción; CVD cobra la comisión sola, no retiene el precio y la protección consiste en poder reclamar la comisión. El aporte es la combinación, que no se encontró en las plataformas revisadas: una plataforma argentina organizada por colegio, con venta y donación, que no custodia dinero de terceros, que cobra una comisión antes de presentar a las partes y en la que el precio se paga en el encuentro, con el artículo a la vista, directo a la cuenta del vendedor o en efectivo, y la operación se cierra con un QR.

## Referencias

Akerlof, G. A. (1970). The market for "lemons": Quality uncertainty and the market mechanism. *The Quarterly Journal of Economics, 84*(3), 488–500. https://doi.org/10.2307/1879431

Banco Central de la República Argentina. (2020). *Comunicación "A" 7153: Transferencias 3.0*. https://www.bcra.gob.ar/archivos/Pdfs/comytexord/A7153.pdf

Colmena Escolar. (s. f.). *Colmena Escolar: comprá y vendé libros y uniformes escolares usados*. Recuperado el 10 de diciembre de 2026, de https://colmenaescolar.com.ar/

Ellen MacArthur Foundation. (2017). *A new textiles economy: Redesigning fashion's future*. https://www.ellenmacarthurfoundation.org/publications/a-new-textiles-economy-redesigning-fashions-future

Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures* [Tesis doctoral, University of California, Irvine]. https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm

Fielding, R., Nottingham, M., & Reschke, J. (Eds.). (2022). *HTTP semantics* (RFC 9110). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc9110

The Go Authors. (s. f.). *MercadoLibre grows with Go*. Recuperado el 10 de diciembre de 2026, de https://go.dev/solutions/mercadolibre

Gu, G., & Zhu, F. (2021). Trust and disintermediation: Evidence from an online freelance marketplace. *Management Science, 67*(2), 794–807. https://doi.org/10.1287/mnsc.2020.3583

Hagiu, A., & Wright, J. (2024). Marketplace leakage. *Management Science, 70*(3), 1529–1553. https://doi.org/10.1287/mnsc.2023.4757

Hardt, D. (Ed.). (2012). *The OAuth 2.0 authorization framework* (RFC 6749). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc6749

Hu, X., Lin, Z., Whinston, A. B., & Zhang, H. (2004). Hope or hype: On the viability of escrow services as trusted third parties in online auction environments. *Information Systems Research, 15*(3), 236–249. https://doi.org/10.1287/isre.1040.0027

International Organization for Standardization & International Electrotechnical Commission. (2024). *Information technology — Automatic identification and data capture techniques — QR code bar code symbology specification* (ISO/IEC 18004:2024). https://www.iso.org/standard/83389.html

Jones, M., Bradley, J., & Sakimura, N. (2015). *JSON Web Token (JWT)* (RFC 7519). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc7519

Katsh, E., & Rule, C. (2016). What we know and need to know about online dispute resolution. *South Carolina Law Review, 67*(2), 329–344. https://scholarcommons.sc.edu/sclr/vol67/iss2/10

Kirchherr, J., Reike, D., & Hekkert, M. (2017). Conceptualizing the circular economy: An analysis of 114 definitions. *Resources, Conservation and Recycling, 127*, 221–232. https://doi.org/10.1016/j.resconrec.2017.09.005

Krawczyk, H., Bellare, M., & Canetti, R. (1997). *HMAC: Keyed-hashing for message authentication* (RFC 2104). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc2104

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.

Mercado Libre. (s. f.-a). *Compra Protegida*. Recuperado el 10 de diciembre de 2026, de https://www.mercadolibre.com.ar/compra-protegida

Mercado Libre. (s. f.-b). *The technological evolution at Mercado Libre: From the monolith to the multicloud platform* [Entrada de blog]. Mercado Libre Tech. Recuperado el 10 de diciembre de 2026, de https://medium.com/mercadolibre-tech/the-technological-evolution-at-mercado-libre-fb269776a4e8

Mercado Pago. (s. f.-a). *Webhooks* [Documentación para desarrolladores]. Recuperado el 18 de noviembre de 2026, de https://www.mercadopago.com.ar/developers/es/docs/your-integrations/notifications/webhooks

Mercado Pago. (s. f.-b). *Configurar notificaciones: Checkout Pro* [Documentación para desarrolladores]. Recuperado el 18 de noviembre de 2026, de https://www.mercadopago.com.ar/developers/es/docs/checkout-pro-preferences/payment-notifications

Mercado Pago. (s. f.-c). *Integrar el procesamiento de pagos* [Documentación para desarrolladores]. Recuperado el 2 de diciembre de 2026, de https://www.mercadopago.com.ar/developers/es/docs/qr-code/payment-processing

Mercado Pago. (s. f.-d). *Obtener Access Token* [Documentación para desarrolladores]. Recuperado el 2 de diciembre de 2026, de https://www.mercadopago.com.ar/developers/es/docs/security/oauth/creation

Myers, G. J., Sandler, C., & Badgett, T. (2011). *The art of software testing* (3.ª ed.). John Wiley & Sons.

Nolan, P. (2020). *Schooly Used Marketplace* [Aplicación móvil]. App Store. https://apps.apple.com/ie/app/schooly-used-marketplace/id1525501933

OWASP Foundation. (s. f.). *Password storage cheat sheet*. Recuperado el 18 de noviembre de 2026, de https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

OWASP Foundation. (2025). *OWASP Top 10:2025*. https://owasp.org/Top10/2025/

PostgreSQL Global Development Group. (s. f.). *pgcrypto: Cryptographic functions* [Documentación de PostgreSQL 16]. Recuperado el 2 de diciembre de 2026, de https://www.postgresql.org/docs/16/pgcrypto.html

Resnick, P., & Zeckhauser, R. (2002). Trust among strangers in Internet transactions: Empirical analysis of eBay's reputation system. En M. R. Baye (Ed.), *The economics of the Internet and e-commerce* (Advances in Applied Microeconomics, Vol. 11, pp. 127–157). https://doi.org/10.1016/S0278-0984(02)11030-3

SCOOL. (s. f.). *SCOOL App: compra y venta de uniformes escolares usados*. Recuperado el 10 de diciembre de 2026, de https://scoolapp.com/

Uniformerly. (s. f.). *Uniformerly: Buy, sell and give away outgrown school uniform to other parents at your school*. Recuperado el 10 de diciembre de 2026, de https://uniformerly.co.uk/

Vinted. (s. f.-a). *Política de seguridad y reembolso*. Recuperado el 10 de diciembre de 2026, de https://www.vinted.com/safety

Vinted. (s. f.-b). *Tarifa Vinted* [Centro de asistencia]. Recuperado el 10 de diciembre de 2026, de https://www.vinted.com/help/5/342-tarifa-vinted

Vinted. (2022, 10 de mayo). *Why is Ruby our main backend language?* [Entrada de blog]. Vinted Engineering. https://engineering.vinted.com/2022/05/10/why-is-ruby-our-main-backend-language/

Wallapop. (s. f.-a). *Backend Engineer* [Aviso de empleo]. Greenhouse. Recuperado el 10 de diciembre de 2026, de https://job-boards.eu.greenhouse.io/wallapop/jobs/4098966101

Wallapop. (s. f.-b). *Envíos Wallapop: cómo funciona, quién paga y cuánto cuesta*. Recuperado el 10 de diciembre de 2026, de https://es.wallapop.com/envios-wallapop

Wallapop. (s. f.-c). *Specific conditions regarding the wallet*. Recuperado el 10 de diciembre de 2026, de https://about.wallapop.com/en/specific-conditions-regarding-the-wallet/
