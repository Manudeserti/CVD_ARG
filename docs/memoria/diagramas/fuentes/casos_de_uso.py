"""Diagramas de casos de uso, uno por módulo, con los objetivos de usuario.
Notación, colores y letra como los del TF de referencia: casos celestes y límite del módulo gris."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)


def cabecera(ancho, alto):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" font-family="Times New Roman, Times, serif" font-size="13" fill="#111">',
            f'<rect width="{ancho}" height="{alto}" fill="#fff"/>']


def limite(s, x, y, w, h, nombre):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f5f5f5" stroke="#666" stroke-width="1.4"/>')
    s.append(f'<text x="{x+w/2}" y="{y+21}" text-anchor="middle" font-weight="700">{escape(nombre)}</text>')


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


MP = 'Mercado Pago'
X, RX, Y0, PASO = 365, 160, 62, 52  # centro y ancho de los casos, primer renglón y separación


def modulo(archivo, nombre, alto, casos, actores, apoyo=None, hereda='', planificador=None):
    """casos: nombres en orden. actores: (renglones, y, códigos). apoyo: (y, códigos) de Mercado Pago."""
    y = {c[3:5]: Y0 + PASO * i for i, c in enumerate(casos)}
    s = cabecera(720 if apoyo else 560, alto)
    limite(s, 190, 8, 350, alto - 16, 'Módulo ' + nombre)
    for _, ya, codigos in actores:
        for c in codigos.split():
            linea(s, f'M107 {ya}L{X-RX} {y[c]}')
    if planificador:
        linea(s, f'M145 {y[planificador]}H{X-RX}')
        sistema(s, 25, y[planificador] - 27, 120, 'Planificador', 'de tareas')
    if apoyo:
        for c in apoyo[1].split():
            linea(s, f'M590 {apoyo[0]}L{X+RX} {y[c]}')
        sistema(s, 590, apoyo[0] - 19, 115, MP)
    s.append(hereda)
    for renglones, ya, _ in actores:
        persona(s, 85, ya, *renglones)
    for c in casos:
        caso(s, X, y[c[3:5]], c, RX)
    s.append('</svg>')
    open(f'{DESTINO}/casos-de-uso-{archivo}.svg', 'w', encoding='utf-8').write('\n'.join(s))


def hereda(padre, *hijo, dx=0):
    """Generalización: el triángulo va debajo del nombre del padre. Con dx, el tramo rodea a los actores del medio."""
    y0 = padre + 60
    yh = hijo[0]
    d = f'M85 {y0+16}V{yh-52}' if not dx else f'M62 {yh}H{85-dx}V{y0+24}H85'
    return (f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.1"/>'
            f'<path d="M85 {y0}L77 {y0+16}H93Z" fill="#fff" stroke="#111" stroke-width="1.1"/>')


VENDEDOR, COMPRADOR = ('Vendedor', 'o donante'), ('Comprador', 'o receptor')
modulo('cuentas', 'Cuentas y catálogo', 470,
       ['CU-01 Registrarse', 'CU-03 Explorar el catálogo', 'CU-31 Pedir el arrepentimiento',
        'CU-29 Modificar los datos de la cuenta', 'CU-30 Borrar la cuenta', 'CU-17 Vincular la cuenta de Mercado Pago'],
       [(('Visitante',), 80, '01 03 31'), (('Usuario',), 235, '29 30'), (VENDEDOR, 385, '17')],
       apoyo=(322, '17'), hereda=hereda(80, 235) + hereda(235, 385))
modulo('publicaciones', 'Publicaciones', 250,
       ['CU-04 Publicar un artículo', 'CU-06 Dar de baja una publicación', 'CU-27 Volver a publicar un artículo',
        'CU-28 Elegir otro colegio'],
       [(VENDEDOR, 135, '04 06 27 28')])
modulo('operaciones', 'Operaciones y reclamos', 700,
       ['CU-13 Consultar las operaciones', 'CU-19 Extender el plazo del encuentro', 'CU-12 Cancelar una operación',
        'CU-07 Reservar un artículo', 'CU-09 Ver el contacto del vendedor', 'CU-08 Pagar la comisión',
        'CU-21 Reclamar la comisión', 'CU-18 Cobrar una venta con QR', 'CU-11 Confirmar la entrega',
        'CU-20 Avisar que el comprador no fue', 'CU-22 Responder un reclamo', 'CU-14 Vencer las operaciones'],
       [(('Usuario',), 110, '13 19 12'), (COMPRADOR, 290, '07 09 08 21'), (VENDEDOR, 495, '18 11 20 22')],
       apoyo=(400, '12 08 21 18 11 20 22 14'), hereda=hereda(110, 290) + hereda(110, 495, dx=65), planificador='14')
modulo('administracion', 'Administración', 300,
       ['CU-23 Resolver un reclamo', 'CU-16 Resolver una solicitud de colegio', 'CU-15 Gestionar las instituciones',
        'CU-26 Consultar el registro de acciones', 'CU-32 Atender un pedido de arrepentimiento'],
       [(('Administrador',), 160, '23 16 15 26 32')], apoyo=(62, '23'))
print('ok')
