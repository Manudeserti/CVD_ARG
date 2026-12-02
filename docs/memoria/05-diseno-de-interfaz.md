# 05 · Diseño de la interfaz

> Borrador. Decisión relacionada: [001](../decisiones/001-stack-frontend.md). Faltan las capturas de los bocetos y de las pantallas terminadas.

La interfaz se diseña primero para celular, porque el escaneo ocurre en el encuentro presencial. La navegación principal es una barra inferior con cuatro íconos: Catálogo, Publicar, Mis artículos y Operaciones; cada nombre es el título de su sección.

La primera visita muestra una bienvenida: el lema, cómo funciona en tres pasos y la elección de la ubicación, que queda guardada en el navegador para filtrar el catálogo. Desde ahí se puede seguir de tres formas: ver los artículos sin cuenta, registrarse o ingresar. La cuenta se arma en la misma pantalla, con dos pestañas (Ingresar y Crear cuenta), y al terminar lleva al catálogo con la ubicación elegida. Registrarse e ingresar se sumaron a la bienvenida porque el lema dice "Comprá. Vendé. Doná.", pero solo el camino de quien busca estaba armado: quien venía a vender o donar tenía que ir al catálogo y tocar Publicar para que recién ahí se le pidiera la cuenta.

Las visitas siguientes y los enlaces directos a un artículo no pasan por la bienvenida. Fuera de ella, el ingreso se sigue pidiendo recién al reservar, publicar o entrar a una sección privada, y al terminar se vuelve a lo que se estaba haciendo. Ver los artículos nunca requiere cuenta (RN-16).

El cambio entre el buscador y la cuenta se anima pieza por pieza: primero sale cada elemento de uno y después entra cada elemento del otro, en menos de un segundo. Si el sistema tiene activada la opción de reducir el movimiento, el cambio es directo. Las pestañas también se recorren con las flechas del teclado.

El estilo surgió de comparar cuatro direcciones visuales: fondo de hoja cuadriculada, títulos manuscritos (Caveat), azul marino y naranja como colores principales, y tarjetas con bordes suaves.

## Mapa de navegación

La navegación se modela con un diagrama de estados, como propone Larman (2003, cap. 29) para las ventanas de una aplicación:
- Cada pantalla es un estado.
- Cada acción del usuario es una transición, con su condición de guarda entre corchetes cuando la tiene.

![Diagrama de estados de la navegación](diagramas/navegacion.svg)

- **Superestado `Bienvenida`:** contiene el `Buscador` y la `Cuenta`, que también es un superestado, con una pestaña por subestado. Siguen la notación de estados anidados de Larman (2003, fig. 29.5):
  - El pseudo-estado inicial de cada superestado marca el subestado con el que empieza.
  - `volverAlInicio` sale del borde de `Cuenta`, así que vale desde las dos pestañas.
  - La transición hacia el catálogo tiene dos eventos, `ingresar, crearCuenta`, uno por pestaña.
- **Superestado `ConMenu`:** agrupa las pantallas que muestran el menú. Las cuatro opciones del menú (`irACatálogo`, `irAPublicar`, `irAMisArtículos` e `irAOperaciones`) salen del borde del superestado, así que valen desde cualquiera de esas pantallas.
- **`pedirIngreso [sin sesión]`:** ocurre al tocar "Ingresar" o al intentar algo que requiere cuenta, como publicar, reservar o ver las operaciones.
- **`ingresar` y `crearCuenta` desde `Ingresar` o `Registro`** llegan al borde de `ConMenu`: como dice la nota, la aplicación vuelve a la pantalla en la que estaba el usuario. Desde la bienvenida, en cambio, se sigue al catálogo.
- **Las dos guardas del estado inicial** eligen la primera pantalla: la bienvenida solo aparece en la primera visita.
- **`MercadoPago` y `Escanear`** quedan fuera del menú: el primero es el sitio externo de pago, y el segundo ocupa toda la pantalla con la cámara.

| Ruta | Función | Requerimientos | Sesión |
|---|---|---|---|
| `/bienvenida` | Presentación, ubicación y cuenta (`?cuenta=ingresar` o `?cuenta=crear`), solo la primera vez | RF-01 | No |
| `/` | Catálogo con filtros en cascada y scroll infinito | RF-03 | No |
| `/publicaciones/:id` | Detalle y reserva | RF-05 | Solo para reservar |
| `/ingresar`, `/registro` | Cuenta, cuando una acción la pide | RF-01 | No |
| `/publicar` | Alta con fotos | RF-02 | Sí |
| `/mis-publicaciones` | Ver y dar de baja | RF-04 | Sí |
| `/transacciones` | Historial | RF-11 | Sí |
| `/transacciones/:id` | Pagar, QR, contacto y cancelar | RF-06 a RF-09 | Sí |
| `/escanear` | Cámara del vendedor | RF-07 | Sí |
| `/admin/solicitudes` | Resolver el alta de colegios | RF-13 | Administrador |

## Qué muestra una operación según su estado

| Estado | Comprador o receptor | Vendedor o donante |
|---|---|---|
| Venta `pendiente` | Pagar, cancelar | Espera del pago, cancelar |
| Venta `retenido` | QR, contacto, cancelar con devolución | Escanear, contacto, cancelar con devolución |
| Donación `pendiente` | QR, contacto, cancelar | Escanear, contacto, cancelar |
| `liberado` | Operación concretada, contacto | Operación concretada, contacto |
| `cancelado`, `reembolsado` | Solo informativo | Solo informativo |

El QR se muestra únicamente en los estados en los que se puede escanear (RN-06). La tabla sigue las reglas RN-04 a RN-10.

## Referencias

Larman, C. (2003). *UML y patrones: Una introducción al análisis y diseño orientado a objetos y al proceso unificado* (2.ª ed.). Pearson Educación.
