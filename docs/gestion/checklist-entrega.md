# Checklist de entrega del Trabajo Final

> Armado el 10/12/2026 a partir de la Estructura del Informe (plantilla Tipo 1), el Instructivo (secciones 3, 5 y 7), la Guía Operativa y el estado del repositorio. Fechas según el plan del 02/12: borrador completo a Remón el 18/12 y entrega el 23/12 (el protocolo dice 26/12, que cae sábado: confirmar con la cátedra).
>
> Marcas: [x] hecho · [~] existe pero falta algo · [ ] falta.

## 1. Informes de avance (Instructivo, sección 3: son obligatorios y van antes del informe final)

- [x] Primer y segundo informe con un solo Gantt (`docs/informes/`), mandados a Remón el 03/12. La cátedra aceptó presentarlos juntos (30/11).
- [ ] **Respuesta de Remón.** Sin respuesta al 10/12 (hilo "Decisión tomada TF"). Las pautas (punto 6) piden su revisión antes de presentar. → Decidir si se le manda un recordatorio.
- [ ] Completar la fecha en los dos .docx y presentarlos a la cátedra.
- [ ] Si cambian, actualizar las copias de Drive ("Trabajo Final CVD - Documentos para el director").

## 2. Pedidos del director (mail del 23/11)

- [x] EDT y bitácora compartidas (27/11). La EDT no se actualiza más.
- [x] Reunión de avance (02/12).
- [~] Gantt con la justificación del atraso: está en los informes; falta que Remón lo confirme.
- [ ] **Indicadores de retrabajo de la IA**: cuántas veces hubo que corregir un pedido y cuántos errores o agregados no pedidos introdujo. No se empezó. Va en el informe final (metodología o evaluación).

## 3. Informe final: secciones preliminares

- [ ] Portada (título, autor, director, departamento, facultad, universidad, mes y año de la defensa).
- [ ] Resumen en español (hasta 300 palabras, un solo párrafo, sin citas) y palabras clave.
- [ ] Abstract en inglés y keywords.
- [ ] Índice general, de figuras y de tablas (automáticos).
- [ ] Dedicatoria y agradecimientos (opcionales).

## 4. Informe final: cuerpo (plantilla Tipo 1)

| Sección | Estado | Dónde está / qué falta |
|---|---|---|
| Introducción: contexto, motivación, problema, alcance | [~] | Cap. 00. Falta confirmar los porcentajes de la encuesta |
| Objetivos general y específicos | [~] | Cap. 00 todavía dice "(propuesta)" |
| Marco teórico | [~] | Cap. 09: borrador; el autor confirma cada afirmación y lo reescribe con su voz. Plazo: 13/12 |
| Estado del arte | [~] | Cap. 09: tabla completa; faltan las referencias de las condiciones de pago de cada sitio y confirmar el monedero de Wallapop |
| Metodología | [~] | Cap. 00 (relevamiento, desarrollo, uso de IA, validación). Sumar los indicadores de IA |
| Herramientas y tecnologías empleadas | [ ] | No hay capítulo. Material: decisiones 001 y 003, cap. 03 y 07 |
| Factibilidad técnica, operativa, temporal y económica; riesgos | [ ] | No hay capítulo. Base: protocolo (factibilidad) y riesgos del cap. 04 |
| Planificación temporal: Gantt | [~] | `docs/informes/gantt.py`; actualizarlo al cierre |
| Camino crítico | [ ] | No está |
| Requerimientos funcionales, no funcionales y restricciones | [x] | Cap. 01 |
| Casos de uso | [x] | Cap. 06 |
| Diseño: arquitectura, datos, patrones, modelo de dominio | [x] | Cap. 02, 03, 05 y 07 |
| Implementación: tecnologías, decisiones técnicas, estructura del código | [ ] | No hay capítulo. Material: `docs/decisiones/`, bitácora, el repositorio |
| Pruebas y validación: plan de pruebas | [~] | Cap. 08. Pendientes en la sección 5 de este checklist |
| Resultados obtenidos y métricas de calidad | [ ] | No hay capítulo. Base: resultados del cap. 08, horas reales contra las 200 h, indicadores de IA |
| Evaluación: cumplimiento de objetivos, limitaciones, riesgos detectados | [ ] | No hay capítulo. Límites conocidos ya anotados: CP-52, acuerdo entre las partes para pedir la devolución |
| Conclusiones y trabajos futuros | [ ] | No hay capítulo. Trabajos futuros: funcionalidades opcionales, devolución por fallas ocultas, temas legales del cap. 04 |
| Referencias bibliográficas (APA 7, una sola lista) | [~] | Repartidas en los cap. 02, 03, 05, 06, 07 y 09: unificarlas |
| Cap. 04 (marco regulatorio): datos personales (Ley 25.326), términos y privacidad, menores de edad | [ ] | Acordado el 02/12; solo documentarlos. Arrepentimiento ya está |

## 5. Validación pendiente (cap. 08)

- [ ] CP-32 (comprar lo propio), CP-33 (dos reservas a la vez), CP-34 (error interno sin detalles): pruebas automáticas chicas.
- [ ] CP-35 (tiempo de respuesta del catálogo): definir la meta con Remón.
- [ ] CP-36 (prueba con usuarios ajenos al desarrollo): definir el alcance ya, porque depende de otras personas.
- [ ] CP-37: sumarlo al recorrido de `flujo.mjs`.
- [x] CP-52 queda como límite conocido (confirmado el 03/12).

## 6. Anexos

- [ ] Manual de usuario, con capturas. No existe.
- [~] Manual técnico: faltan capturas, y en "Compra de prueba", paso 1, todavía dice que hay que vincular Mercado Pago (ahora es opcional).
- [~] Diagramas completos (`docs/memoria/diagramas/`).
- [ ] Código fuente referenciado (fragmentos relevantes o link al repositorio).
- [ ] Registro de uso de IA (`docs/uso-de-ia.md`): completar la revisión de capítulos del 02/12 y del 03/12 y la revisión del cap. 09 (06/12).

## 7. Armado y revisión final (Instructivo 5.6 y Guía Operativa)

- [ ] Decidir el formato del documento final (Word o PDF) y unir los capítulos en el orden de la plantilla.
- [ ] Trazabilidad: problema → objetivos → requerimientos → diseño → implementación → pruebas → resultados → conclusiones. La matriz del cap. 08 ya cubre la parte de requerimientos y pruebas.
- [ ] Ortografía, formato, términos consistentes (vocabulario de Larman), numeración automática, figuras, tablas y anexos citados desde el cuerpo.
- [ ] Revisar que la escritura no "suene a IA".
- [ ] Borrador completo a Remón (18/12) y correcciones.
- [ ] Horas al día en `horas.csv` (106,4 h al 06/12; faltan del 07 al 10/12).
- [ ] Entrega (23/12; confirmar la fecha y la forma de entrega con la cátedra).

## 8. Defensa (Guía Operativa)

- [ ] Presentación centrada en problema, objetivos, solución, validación, resultados y conclusiones.
- [ ] Demostración en vivo (cuentas de prueba y, si se muestra un cobro, habilitar las cuentas reales por CP-52).
- [ ] Respaldo del proyecto (repositorio, base de datos, capturas).
