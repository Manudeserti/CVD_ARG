"""Diagramas de casos de uso (Larman): contexto con los objetivos de usuario (figs. 6.2 a 6.4) e inclusiones (fig. 25.1).
Colores y letra como los diagramas de casos de uso del TF de referencia: casos celestes y límite del sistema gris."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)


def cabecera(ancho, alto):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" font-family="Times New Roman, Times, serif" font-size="13" fill="#111">',
            '<defs><marker id="abierta" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#111" stroke-width="1.2"/></marker></defs>',
            f'<rect width="{ancho}" height="{alto}" fill="#fff"/>']


def limite(s, x, y, w, h):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f5f5f5" stroke="#666" stroke-width="1.4"/>')
    s.append(f'<text x="{x+w/2}" y="{y+21}" text-anchor="middle" font-weight="700">Plataforma CVD</text>')


def caso(s, x, y, nombre, rx=160, ry=20):
    s.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#dae8fc" stroke="#6c8ebf" stroke-width="1.2"/>')
    s.append(f'<text x="{x}" y="{y+5}" text-anchor="middle">{escape(nombre)}</text>')


def persona(s, x, y, *renglones):
    s.append(f'<g fill="none" stroke="#111" stroke-width="1.6"><circle cx="{x}" cy="{y-38}" r="12"/>'
             f'<path d="M{x} {y-26}V{y+8}M{x-20} {y-12}H{x+20}M{x} {y+8}L{x-16} {y+34}M{x} {y+8}L{x+16} {y+34}"/></g>')
    for i, r in enumerate(renglones):
        s.append(f'<text x="{x}" y="{y+53+15*i}" text-anchor="middle">{escape(r)}</text>')


def sistema(s, x, y, w, *renglones):
    """Actor que es un sistema informático: caja con «actor» (fig. 6.4)."""
    h = 22 + 16 * len(renglones)
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#111" stroke-width="1.2"/>')
    s.append(f'<text x="{x+w/2}" y="{y+17}" text-anchor="middle" font-size="11">«actor»</text>')
    for i, r in enumerate(renglones):
        s.append(f'<text x="{x+w/2}" y="{y+34+16*i}" text-anchor="middle">{escape(r)}</text>')


def linea(s, d):
    s.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.1"/>')


# --- Contexto: solo objetivos de usuario; actores principales a la izquierda y de apoyo a la derecha (fig. 6.3) ---
s = cabecera(1060, 1410)
limite(s, 225, 12, 620, 1386)
X, RX = 535, 190
filas = ['CU-01 Registrarse', 'CU-03 Explorar el catálogo', 'CU-31 Pedir el arrepentimiento',
         'CU-13 Consultar las operaciones', 'CU-19 Extender el plazo del encuentro', 'CU-12 Cancelar una operación',
         'CU-29 Modificar los datos de la cuenta', 'CU-30 Borrar la cuenta',
         'CU-07 Reservar un artículo', 'CU-08 Pagar la comisión', 'CU-09 Ver el contacto del vendedor',
         'CU-21 Reclamar la comisión',
         'CU-18 Cobrar una venta con QR', 'CU-11 Confirmar la entrega', 'CU-20 Avisar que el comprador no fue',
         'CU-22 Responder un reclamo', 'CU-17 Vincular la cuenta de Mercado Pago', 'CU-04 Publicar un artículo',
         'CU-06 Dar de baja una publicación', 'CU-27 Volver a publicar un artículo', 'CU-28 Elegir otro colegio',
         'CU-23 Resolver un reclamo', 'CU-16 Resolver una solicitud de colegio', 'CU-15 Gestionar las instituciones',
         'CU-26 Consultar el registro de acciones', 'CU-32 Atender un pedido de arrepentimiento', 'CU-14 Vencer las operaciones']
Y = {f[:5]: 60 + 50 * i for i, f in enumerate(filas)}
VIS, USU, COM, VEN, ADM, MP = (90, 110), (90, 310), (90, 535), (90, 860), (90, 1210), (900, 700)

for actor, casos in [(VIS, '01 03 31'), (USU, '13 19 12 29 30'), (COM, '07 08 09 21'), (VEN, '18 11 20 22 17 04 06 27 28'), (ADM, '23 16 15 26 32')]:
    for c in casos.split():
        linea(s, f'M{actor[0]+22} {actor[1]}L{X-RX} {Y["CU-"+c]}')
linea(s, f'M180 {Y["CU-14"]}H{X-RX}')
for c in '08 21 12 18 22 17 23 14'.split():
    linea(s, f'M{MP[0]} {MP[1]+19}L{X+RX} {Y["CU-"+c]}')
# generalización: el Usuario es un Visitante registrado; Comprador y Vendedor son roles del Usuario
(_, yv), (_, yu), (_, yc), (_, yve) = VIS, USU, COM, VEN
linea(s, f'M90 {yv+85}V{yu-50}M90 {yu+81}V{yc-50}M62 {yve}H30V{yu+105}H90')
for y in (yv+69, yu+65):
    s.append(f'<path d="M90 {y}L82 {y+16}H98Z" fill="#fff" stroke="#111" stroke-width="1.1"/>')
persona(s, *VIS, 'Visitante')
persona(s, *USU, 'Usuario')
persona(s, *COM, 'Comprador', 'o receptor')
persona(s, *VEN, 'Vendedor', 'o donante')
persona(s, *ADM, 'Administrador')
sistema(s, 30, Y['CU-14'] - 27, 150, 'Planificador', 'de tareas')
sistema(s, *MP, 130, 'Mercado Pago')
for f in filas:
    caso(s, X, Y[f[:5]], f, RX)
s.append('</svg>')
open(f'{DESTINO}/casos-de-uso.svg', 'w', encoding='utf-8').write('\n'.join(s))

# --- Inclusiones: el caso de uso base apunta al que incluye (fig. 25.1) ---
s = cabecera(1000, 560)
limite(s, 20, 12, 790, 535)
BASES = {'CU-04 Publicar un artículo': 70, 'CU-08 Pagar la comisión': 125, 'CU-14 Vencer las operaciones': 180,
         'CU-22 Responder un reclamo': 235, 'CU-23 Resolver un reclamo': 290, 'CU-12 Cancelar una operación': 345,
         'CU-21 Reclamar la comisión': 400, 'CU-20 Avisar que el comprador no fue': 455, 'CU-11 Confirmar la entrega': 510}
INCLUIDOS = {'CU-05 Pedir el alta de un colegio': 70, 'CU-24 Devolver la comisión': 235, 'CU-25 Anular el código de cobro': 430}


def incluye(base, incluido, dx):
    y0, y1 = BASES[base], INCLUIDOS[incluido]
    x0, x1 = 353, 529
    s.append(f'<path d="M{x0} {y0}L{x1} {y1}" fill="none" stroke="#111" stroke-dasharray="6 4" marker-end="url(#abierta)"/>')
    xm = x0 + (x1 - x0) * dx
    s.append(f'<text x="{xm}" y="{y0 + (y1 - y0) * dx - 5}" text-anchor="middle" font-size="11" stroke="#fff" stroke-width="4" paint-order="stroke">«include»</text>')


b, i = list(BASES), list(INCLUIDOS)
incluye(b[0], i[0], .5)
for n, dx in ((1, .3), (2, .3), (3, .25), (4, .3), (5, .25), (6, .4)):
    incluye(b[n], i[1], dx)
for n, dx in ((5, .6), (6, .6), (7, .5), (8, .45)):
    incluye(b[n], i[2], dx)
linea(s, 'M855 300L790 235M855 325L790 430')
sistema(s, 855, 293, 130, 'Mercado Pago')
for n, y in BASES.items():
    caso(s, 195, y, n, 158)
for n, y in INCLUIDOS.items():
    caso(s, 660, y, n, 130)
s.append('</svg>')
open(f'{DESTINO}/casos-de-uso-inclusiones.svg', 'w', encoding='utf-8').write('\n'.join(s))
print('ok')
