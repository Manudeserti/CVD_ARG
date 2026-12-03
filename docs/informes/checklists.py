# Genera los checklists de los informes de avance.
# Requiere python-docx. Uso: python checklists.py <carpeta de salida> <gantt.png>
import sys
from gantt import FECHA_INFORME  # al importarlo también se regenera gantt.svg; el PNG se hace aparte
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

SALIDA = sys.argv[1]
T, P, N = 0, 1, 2

CAUSA = "el trabajo se pausó entre el 22/08 y el 01/11/2026 porque el alumno estaba en pleno desarrollo de otro proyecto (hot-ar)."
CAMBIO = "Además, el 02/12 cambió la forma de cobro"

ALCANCE = ("El protocolo preveía que la plataforma retuviera el pago hasta confirmar la entrega. El 02/12/2026 se reemplazó: el comprador paga por adelantado solo la comisión y, en el encuentro, "
           "le paga el precio al vendedor con un código QR de Mercado Pago de la cuenta del vendedor. Así la plataforma no guarda dinero de terceros, que tiene exigencias legales (BCRA y UIF). "
           "La validación presencial con QR y el resto del alcance se mantienen. Se trató en conjunto con el director. "
           "No cambia la fecha de entrega.")

def j(hecho, pendiente, causa, efecto, accion, fecha):
    return [("Realizado: ", hecho), ("Pendiente: ", pendiente), ("Causa: ", causa), ("Efecto: ", efecto), ("Acción correctiva: ", accion), ("Nueva fecha: ", fecha)]

PRIMERO = [
    ("Introducción", P, j(
        "borrador con contexto, motivación, problema y alcance, basado en el protocolo y la encuesta, y actualizado con el cambio en la forma de cobro.",
        "versión final con las correcciones del director.",
        CAUSA, "no afecta otras tareas ni la fecha de entrega.",
        "reescribir el borrador e incorporar las observaciones del director.", "11/12/2026.")),
    ("Objetivos", P, j(
        "objetivo general definido en el protocolo y borrador de ocho objetivos específicos, actualizados con el cambio en la forma de cobro.",
        "validar los objetivos específicos con el director.",
        CAUSA + " " + CAMBIO + ", que figura en el objetivo general.",
        "los requerimientos están vinculados a esta propuesta y podrían ajustarse. No afecta la fecha de entrega.",
        "incorporar las observaciones del director y ajustar los objetivos.", "11/12/2026.")),
    ("Marco teórico o estado del arte", P, j(
        "comparación con soluciones existentes en el protocolo, ampliada con otras plataformas; encuesta con 383 respuestas; relevamiento de las normas sobre custodia de dinero de terceros y defensa del consumidor, y documentación técnica oficial de Mercado Pago. Las fuentes académicas están buscadas, ordenadas por tema y actualizadas a la nueva forma de cobro.",
        "leer las fuentes y redactar las dos secciones con citas en APA 7. Marco teórico: economía circular, confianza en los mercados entre particulares, comisión por adelantado y reclamos, marco legal, pasarelas de pago, códigos QR y seguridad de la API. Estado del arte: tabla comparativa con tecnología, limitaciones y diferencial.",
        CAUSA + " La lectura, prevista desde el 18/11, se postergó por la documentación del proyecto y por el cambio en la forma de cobro, que obligó a revisar las fuentes.",
        "no demora la implementación. Deja menos tiempo para redactar la memoria, sin mover la fecha de entrega.",
        "leer las fuentes desde el 03/12, vincular cada concepto con el diseño, la implementación y las pruebas, y revisar el avance con el director.", "13/12/2026.")),
    ("Metodología", P, j(
        "borrador con las metodologías de relevamiento, desarrollo y validación.",
        "versión final con las correcciones del director.",
        CAUSA, "no afecta otras tareas ni la fecha de entrega.",
        "reescribir el borrador e incorporar las observaciones del director.", "11/12/2026.")),
    ("Requerimientos preliminares", T, None),
]

SEGUNDO = [
    ("Requerimientos completos", P, j(
        "19 requerimientos funcionales, 13 no funcionales, 27 reglas de negocio, restricciones y 25 casos de uso, con los principales en formato completo según Larman. Todo actualizado con la nueva forma de cobro.",
        "validación con el director y definición de la meta de tiempo de respuesta (RNF-10).",
        CAUSA + " Los requerimientos ya estaban definidos en el protocolo y en la encuesta; los casos de uso se completaron después del código. " + CAMBIO + " y hubo que actualizarlos.",
        "no afecta la fecha de entrega. La nueva forma de cobro ya está implementada.",
        "incorporar las observaciones del director.", "11/12/2026.")),
    ("Diseño del sistema", P, j(
        "arquitectura en capas, diagramas de despliegue (con componentes) y de paquetes, modelo del dominio, modelo de datos, diagramas de estados (incluida la navegación) y de secuencia, seguridad y patrones, según la notación UML de Larman. Todo actualizado con la nueva forma de cobro.",
        "validación con el director.",
        CAUSA + " Las decisiones de diseño se tomaron al implementar, evaluando alternativas, y quedaron registradas; los diagramas UML se formalizaron después. " + CAMBIO + " y hubo que actualizarlos.",
        "no afecta la fecha de entrega. La nueva forma de cobro ya está implementada.",
        "incorporar las observaciones del director.", "11/12/2026.")),
    ("Implementación", T, None),
    ("Plan de pruebas", P, j(
        "estrategia, tipos de prueba, entornos, criterios de aceptación, 52 casos de prueba y matriz de trazabilidad con los requerimientos. 46 casos se ejecutaron con el resultado esperado. La comisión se probó en el entorno de pruebas de Mercado Pago y el cobro con QR, con pagos reales de $ 100.",
        "tres pruebas automáticas (CP-32 a CP-34), la medición de tiempos (CP-35), la prueba con usuarios (CP-36) y sumar CP-37, ya ejecutado a mano, al recorrido automático. CP-52 falló: con un vendedor de prueba, Mercado Pago no generó el QR, por una causa sin confirmar. Con una cuenta real funcionó (CP-51).",
        CAUSA + " " + CAMBIO + ": se agregaron casos y se repitieron pruebas.",
        "se acorta el tiempo disponible para la validación, sin mover la fecha de entrega.",
        "completar los casos pendientes, acordar con el director el alcance de la prueba con usuarios y dejar CP-52 como límite conocido del prototipo.", "14/12/2026.")),
]

COLUMNAS = ["Ítem solicitado", "Cumplido totalmente", "Cumplido parcialmente", "Muy demorado o no cumplido", "Justificación, acción correctiva y nueva fecha"]
ANCHOS = [Cm(3.8), Cm(2.6), Cm(2.8), Cm(2.5), Cm(14.0)]

def sombra(celda, color="E8ECF2"):
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color)
    celda._tc.get_or_add_tcPr().append(s)

def poner(celda, texto, negrita=False, centrado=False):
    p = celda.paragraphs[0]; r = p.add_run(texto); r.bold = negrita
    if centrado: p.alignment = WD_ALIGN_PARAGRAPH.CENTER

def generar(titulo, nota, filas, archivo):
    doc = Document()
    estilo = doc.styles["Normal"]; estilo.font.name = "Arial"; estilo.font.size = Pt(9.5)
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE; s.page_width, s.page_height = Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.3)

    p = doc.add_paragraph(); r = p.add_run("UNMDP · Facultad de Ingeniería · Ingeniería en Informática"); r.font.size = Pt(9)
    p = doc.add_paragraph(); r = p.add_run(titulo); r.bold = True; r.font.size = Pt(15)
    doc.add_paragraph("Plataforma web de economía escolar circular con mecanismo de validación de transacciones")
    if nota:
        doc.add_paragraph(nota)
    p = doc.add_paragraph(); p.add_run("Cambio de alcance: ").bold = True; p.add_run(ALCANCE)

    datos = doc.add_table(rows=2, cols=5); datos.style = "Table Grid"
    for i, (t, v) in enumerate([
        ("Estudiante", "Manuel Deserti"), ("Director", "Cristian Ariel Remon"), ("Codirector", "No tiene"),
        ("Tipo de TF", "Tipo 1: Proyecto de Ingeniería"), ("Fecha", f"{FECHA_INFORME:%d/%m/%Y}"),
    ]):
        poner(datos.cell(0, i), t, negrita=True); sombra(datos.cell(0, i)); poner(datos.cell(1, i), v)
    doc.add_paragraph()

    tabla = doc.add_table(rows=1, cols=5); tabla.style = "Table Grid"; tabla.autofit = False
    for i, c in enumerate(COLUMNAS):
        poner(tabla.rows[0].cells[i], c, negrita=True, centrado=0 < i < 4); sombra(tabla.rows[0].cells[i])
    for item, estado, justificacion in filas:
        celdas = tabla.add_row().cells
        poner(celdas[0], item, negrita=True)
        poner(celdas[1 + estado], "X", negrita=True, centrado=True)
        if justificacion:
            for n, (rotulo, texto) in enumerate(justificacion):
                p = celdas[4].paragraphs[0] if n == 0 else celdas[4].add_paragraph()
                p.paragraph_format.space_after = Pt(2)
                p.add_run(rotulo).bold = True; p.add_run(texto)
    for fila in tabla.rows:
        fila._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))  # que una fila no se parta entre páginas
        for i, ancho in enumerate(ANCHOS):
            fila.cells[i].width = ancho

    doc.add_page_break()
    p = doc.add_paragraph(); r = p.add_run("Diagrama de Gantt actualizado"); r.bold = True; r.font.size = Pt(13)
    doc.add_picture(sys.argv[2], width=Cm(25.6))
    doc.save(f"{SALIDA}/{archivo}")

generar("Checklist del Primer Informe de Avance",
        "Este informe estaba previsto para el 14/10/2026 en el protocolo y se presenta fuera de término, por la pausa del proyecto indicada abajo.",
        PRIMERO, "primer-informe-de-avance.docx")
generar("Checklist del Segundo Informe de Avance", None, SEGUNDO, "segundo-informe-de-avance.docx")

for a in ("primer-informe-de-avance.docx", "segundo-informe-de-avance.docx"):
    d = Document(f"{SALIDA}/{a}")
    t = d.tables[1]
    print(a, len(t.rows), "filas;", [sum(c.text == "X" for c in [f.cells[i] for f in t.rows]) for i in (1, 2, 3)], "imagenes", len(d.inline_shapes))
