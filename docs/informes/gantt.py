"""Genera gantt.svg. Para actualizarlo, cambiar FECHA_INFORME y TAREAS y volver a correrlo."""
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

FECHA_INFORME = date(2026, 12, 16)
ENTREGA = date(2026, 12, 26)
PAUSA = (date(2026, 8, 22), date(2026, 11, 1))

d = lambda dia, mes: date(2026, mes, dia)  # noqa: E731

# nombre, estado, previsto en el protocolo, trabajado, reprogramado
TAREAS = [
    ("1. Relevamiento y especificación", "Finalizada", (d(21, 9), d(1, 10)), [(d(28, 5), d(14, 9)), (d(2, 11), d(9, 11)), (d(16, 11), d(16, 11)), (d(2, 12), d(2, 12)), (d(14, 12), d(14, 12))], None),
    ("2. Arquitectura, datos y UI/UX", "Finalizada", (d(1, 10), d(15, 10)), [(d(13, 8), d(13, 8)), (d(2, 11), d(2, 11)), (d(9, 11), d(9, 11)), (d(16, 11), d(16, 11)), (d(1, 12), d(2, 12)), (d(14, 12), d(14, 12))], None),
    ("3. Backend y API", "Finalizada", (d(15, 10), d(3, 11)), [(d(9, 8), d(22, 8)), (d(1, 11), d(9, 11)), (d(15, 12), d(16, 12))], None),
    ("4. Módulo transaccional", "Finalizada", (d(3, 11), d(15, 11)), [(d(14, 8), d(16, 8)), (d(1, 11), d(3, 11)), (d(2, 12), d(2, 12))], None),
    ("5. Validación QR", "Finalizada", (d(15, 11), d(25, 11)), [(d(14, 8), d(14, 8)), (d(9, 11), d(9, 11)), (d(2, 12), d(2, 12))], None),
    ("6. Frontend responsive", "Finalizada", (d(25, 11), d(12, 12)), [(d(9, 11), d(9, 11)), (d(1, 12), d(2, 12))], None),
    ("7. Testing y despliegue", "En curso", (d(12, 12), d(22, 12)), [(d(2, 11), d(9, 11)), (d(1, 12), d(3, 12)), (d(16, 12), d(16, 12))], (d(17, 12), d(19, 12))),
    ("8a. Marco teórico y estado del arte", "Finalizada", None, [(d(18, 11), d(18, 11)), (d(2, 12), d(11, 12))], None),
    ("8b. Memoria", "En curso", (d(22, 12), d(26, 12)), [(d(2, 11), d(9, 11)), (d(16, 11), d(18, 11)), (d(27, 11), d(27, 11)), (d(1, 12), d(3, 12)), (d(14, 12), d(16, 12))], (d(17, 12), d(22, 12))),
    ("8c. Manuales de usuario y técnico", "En curso", (d(22, 12), d(26, 12)), [(d(2, 11), d(2, 11)), (d(2, 12), d(2, 12)), (d(16, 12), d(16, 12))], (d(17, 12), d(20, 12))),
    ("8d. Indicadores de retrabajo IA", "Demorada", None, [], (d(17, 12), d(20, 12))),
]
# Camino crítico (Instructivo 7.9.2): tareas sin holgura, cuya demora corre la entrega.
# 7 tiene que terminar para cerrar la memoria (8b), y sin memoria no hay entrega.
CRITICAS = ("7.", "8b.")
ROJO = "#b3261e"
HITOS = [  # fecha, nombre, etiqueta a la derecha, línea de la etiqueta
    (d(14, 10), "1.er informe previsto (no presentado)", False, 25),
    (d(19, 11), "2.º informe previsto (postergado)", False, 25),
    (d(2, 12), "Cambio de alcance: forma de cobro", False, 56),
    (d(15, 12), "Envío de ambos informes", True, 56),
    (ENTREGA, "Entrega final", True, 25),
]

COLOR = {"Finalizada": "#2f7d4f", "En curso": "#2469a6", "Demorada": "#c8641e", "Pendiente": "#8a8f98"}
ANCHO_SVG, X0, ANCHO, FILA, Y0 = 1800, 440, 1320, 54, 112
COL_ESTADO = 330
ALTO_HITOS = 74
# El eje arranca en agosto: lo anterior es la etapa de propuesta y encuesta, previa al cronograma del protocolo.
EJE_DESDE, EJE_HASTA = date(2026, 8, 1), date(2027, 1, 10)
MESES = [(8, "Agosto"), (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre")]


def x(fecha):
    return X0 + (max(fecha, EJE_DESDE) - EJE_DESDE).days / (EJE_HASTA - EJE_DESDE).days * ANCHO


def barra(desde, hasta, y, alto, **atributos):
    izquierda, derecha = x(desde), max(x(hasta), x(desde) + 6)
    extras = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in atributos.items())
    return f'<rect x="{izquierda:.1f}" y="{y}" width="{derecha - izquierda:.1f}" height="{alto}" {extras}/>'


def texto(px, py, contenido, **atributos):
    extras = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in atributos.items())
    return f'<text x="{px:.1f}" y="{py}" {extras}>{escape(contenido)}</text>'


alto_total = Y0 + FILA * len(TAREAS) + ALTO_HITOS + 90 + 26 * 3
partes = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO_SVG} {alto_total}" font-family="Arial, Helvetica, sans-serif" font-size="15" fill="#17233b">',
    '<defs><pattern id="rayas" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#fff"/><rect width="3.5" height="8" fill="#c8641e"/></pattern></defs>',
    f'<rect width="{ANCHO_SVG}" height="{alto_total}" fill="#fff"/>',
    texto(20, 38, "Trabajo Final CVD: diagrama de Gantt actualizado", font_size=24, font_weight=700),
    texto(20, 66, f"Situación al {FECHA_INFORME:%d/%m/%Y}. Responsable de todas las tareas: Manuel Deserti. Entrega prevista: {ENTREGA:%d/%m/%Y}.", font_size=16),
    texto(20, Y0 - 12, "Tarea", font_weight=700),
    texto(COL_ESTADO, Y0 - 12, "Estado", font_weight=700),
]

fondo = FILA * len(TAREAS) + ALTO_HITOS
partes.append(barra(PAUSA[0], PAUSA[1], Y0, fondo, fill="#eceef2"))
partes.append(texto((x(PAUSA[0]) + x(PAUSA[1])) / 2, Y0 + 7 * FILA + 33, "Pausa", text_anchor="middle", fill="#6a7180"))

for numero, mes in MESES:
    inicio_mes = date(2026, numero, 1)
    partes.append(f'<line x1="{x(inicio_mes):.1f}" y1="{Y0 - 4}" x2="{x(inicio_mes):.1f}" y2="{Y0 + fondo}" stroke="#d5d9e0"/>')
    partes.append(texto(x(inicio_mes) + 6, Y0 - 12, mes, font_weight=700))

for fila, (nombre, estado, previsto, trabajado, nuevo) in enumerate(TAREAS):
    y = Y0 + fila * FILA
    partes.append(f'<line x1="20" y1="{y}" x2="{X0 + ANCHO}" y2="{y}" stroke="#e3e6ec"/>')
    partes.append(texto(20, y + 33, nombre))
    partes.append(texto(COL_ESTADO, y + 33, estado, fill=COLOR[estado], font_weight=700))
    if previsto:
        partes.append(barra(*previsto, y + 9, 10, fill="#a8afbc"))
    for desde, hasta in trabajado:
        partes.append(barra(desde, hasta, y + 25, 18, fill=COLOR["Finalizada"] if estado == "Finalizada" else COLOR["En curso"]))
        if desde < EJE_DESDE:  # la barra empieza antes del eje: se aclara dónde empezó
            partes.append(texto(x(EJE_DESDE) + 8, y + 39, f"desde el {desde:%d/%m} (propuesta, encuesta y protocolo)", fill="#fff", font_size=13))
    if nuevo:
        critica = nombre.startswith(CRITICAS)
        partes.append(barra(*nuevo, y + 25, 18, fill="url(#rayas)", stroke=ROJO if critica else "#c8641e", stroke_width=2.5 if critica else 1))

y_hitos = Y0 + len(TAREAS) * FILA

# Flechas del camino crítico: fin de 7 → fin de 8b → entrega
fila = {nombre.split(" ")[0]: i for i, (nombre, *_) in enumerate(TAREAS)}
fin = {nombre.split(" ")[0]: nuevo[1] for nombre, _, _, _, nuevo in TAREAS if nuevo}
y7, y8b = Y0 + fila["7."] * FILA + 43, Y0 + fila["8b."] * FILA + 25
y_entrega = y_hitos + 20
partes.append(f'<defs><marker id="punta" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="{ROJO}"/></marker></defs>')
partes.append(f'<path d="M{x(fin["7."]):.1f} {y7}V{y8b - 2}" stroke="{ROJO}" stroke-width="2" fill="none" marker-end="url(#punta)"/>')
partes.append(f'<path d="M{x(fin["8b."]):.1f} {y8b + 18}V{y_entrega}H{x(ENTREGA) - 11:.1f}" stroke="{ROJO}" stroke-width="2" fill="none" marker-end="url(#punta)"/>')

partes.append(f'<line x1="20" y1="{y_hitos}" x2="{X0 + ANCHO}" y2="{y_hitos}" stroke="#e3e6ec"/>')
partes.append(texto(20, y_hitos + 26, "Hitos", font_weight=700))
for fecha, nombre, derecha, linea in HITOS:
    px = x(fecha)
    partes.append(f'<path d="M{px:.1f} {y_hitos + 10}l9 10l-9 10l-9-10z" fill="#17233b"/>')
    partes.append(texto(px + (14 if derecha else -14), y_hitos + linea, nombre, text_anchor="start" if derecha else "end", font_size=14))

hoy = x(FECHA_INFORME)
partes.append(f'<line x1="{hoy:.1f}" y1="{Y0 - 4}" x2="{hoy:.1f}" y2="{Y0 + fondo}" stroke="#b3261e" stroke-width="2"/>')

y_ley = Y0 + fondo + 36
leyenda = [
    ('<rect x="{x}" y="{y4}" width="36" height="10" fill="#a8afbc"/>', "Previsto en el protocolo"),
    ('<rect x="{x}" y="{y}" width="36" height="18" fill="#2f7d4f"/>', "Trabajado, tarea finalizada"),
    ('<rect x="{x}" y="{y}" width="36" height="18" fill="#2469a6"/>', "Trabajado, tarea abierta"),
    ('<rect x="{x}" y="{y}" width="36" height="18" fill="url(#rayas)" stroke="#c8641e"/>', "Reprogramado"),
    ('<rect x="{x}" y="{y}" width="36" height="18" fill="#eceef2"/>', "Pausa del proyecto"),
    ('<line x1="{xm}" x2="{xm}" y1="{y}" y2="{y2}" stroke="#b3261e" stroke-width="2"/>', "Fecha del informe"),
    ('<rect x="{x}" y="{y}" width="36" height="18" fill="url(#rayas)" stroke="#b3261e" stroke-width="2.5"/>', "Camino crítico"),
]
px = 20
for forma, etiqueta in leyenda:
    partes.append(forma.format(x=px, xm=px + 18, y=y_ley, y4=y_ley + 4, y2=y_ley + 18))
    partes.append(texto(px + 46, y_ley + 15, etiqueta))
    px += 46 + len(etiqueta) * 8 + 44  # ~8 px por carácter a 15 px

partes.append(texto(20, y_ley + 58, "La causa de la pausa (22/08 al 01/11/2026) y de cada desvío, con su acción correctiva y nueva fecha, está en los checklists."))
partes.append(texto(20, y_ley + 84, "El 02/12/2026 se reemplazó la retención del pago por una comisión por adelantado y el pago del precio en el encuentro. Por eso, y por la revisión de los capítulos y dos cambios del 15 y el 16/12, hay trabajo posterior en tareas ya finalizadas."))
partes.append(texto(20, y_ley + 110, f"Dependencias principales (camino crítico): 7. Testing y despliegue → 8b. Memoria → Entrega final. Una demora en cualquiera de ellas corre la entrega; el margen es de {(ENTREGA - fin['8b.']).days} días.", fill=ROJO))
partes.append("</svg>")

Path(__file__).with_name("gantt.svg").write_text("\n".join(partes), encoding="utf-8")
