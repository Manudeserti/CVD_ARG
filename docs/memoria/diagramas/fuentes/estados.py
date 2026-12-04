"""Genera los diagramas de estados de la memoria con la notación de Larman (cap. 29)."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)


def svg(ancho, alto, estados, transiciones, extras=''):
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#111">',
         '<defs><marker id="flecha" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#111" stroke-width="1.2"/></marker></defs>',
         f'<rect width="{ancho}" height="{alto}" fill="#fff"/>', extras]
    for nombre, x0, y0, x1, y1 in estados:
        s.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="14" fill="#fff" stroke="#111" stroke-width="1.2"/>')
        s.append(f'<text x="{(x0+x1)/2}" y="{(y0+y1)/2+4}" text-anchor="middle">{escape(nombre)}</text>')
    for camino, etiquetas in transiciones:
        s.append(f'<path d="{camino}" fill="none" stroke="#111" stroke-width="1.1" marker-end="url(#flecha)"/>')
        for x, y, texto, *ancla in etiquetas:
            a = ancla[0] if ancla else 'start'
            s.append(f'<text x="{x}" y="{y}" text-anchor="{a}">{escape(texto)}</text>')
    s.append('</svg>')
    return '\n'.join(s)


inicial = lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="#111"/>'

superestado = lambda x0, y0, x1, y1, nombre: (
    f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="18" fill="none" stroke="#111" stroke-width="1.2"/>'
    f'<text x="{x0+14}" y="{y0+21}" font-weight="700">{nombre}</text>')

# SinConcretar hereda precioPagado a todos sus subestados y Reclamable, reclamar a los suyos (Larman, fig. 29.5).
# ConfirmadoSinContacto y ConfirmadoConContacto son el mismo valor de estado_pago: los distingue contacto_visto_en
operacion = svg(1430, 710,
    estados=[('Pendiente', 110, 200, 220, 240), ('ConfirmadoSinContacto', 325, 200, 485, 240), ('Arrepentido', 400, 450, 530, 490),
             ('ConfirmadoConContacto', 640, 200, 805, 240), ('Vencido', 950, 130, 1080, 170), ('NoVino', 950, 215, 1080, 255),
             ('CancelóVendedor', 950, 330, 1080, 370), ('EnReclamo', 800, 470, 930, 510), ('Cancelado', 640, 590, 770, 630),
             ('Concretado', 1260, 200, 1400, 240), ('Reembolsado', 1260, 590, 1400, 630)],
    transiciones=[
        ('M27 220H109', [(66, 212, 'reservar', 'middle')]),
        ('M220 220H324', [(272, 212, 'comisiónPagada', 'middle')]),
        ('M485 220H639', [(540, 212, 'verContacto', 'middle')]),
        ('M165 200V30H1350V199', [(700, 23, 'confirmarEntrega [donación]', 'middle')]),
        ('M165 240V610H639', [(173, 602, 'cancelar, vencerPlazo')]),
        ('M465 240V449', [(459, 330, 'cancelar', 'end'), (459, 344, '[comprador],', 'end'), (459, 358, 'vencerPlazo /', 'end'), (459, 372, 'devolverComisión', 'end')]),
        ('M345 240V690H1330V631', [(360, 683, 'cancelar [vendedor] / devolverComisión')]),
        ('M670 200V160H740V199', [(668, 136, 'extenderPlazo'), (668, 150, '[no extendida]')]),
        ('M785 200V80H1290V199', [(1140, 73, 'confirmarEntrega [en efectivo]')]),
        ('M805 210H870V150H949', [(878, 143, 'vencerPlazo')]),
        ('M805 232H949', [(942, 225, 'avisarNoVino', 'end')]),
        ('M785 240V350H949', [(793, 343, 'cancelar [vendedor]')]),
        ('M680 240V589', [(674, 430, 'cancelar', 'end'), (674, 444, '[comprador]', 'end')]),
        ('M725 290V490H799', [(733, 400, 'reclamar [en plazo]')]),
        ('M1080 350H1370V589', [(1140, 343, 'reclamar [en plazo] / devolverComisión')]),
        ('M860 510V600H771', [(868, 556, 'resolverReclamo'), (868, 570, '[a favor del vendedor]')]),
        ('M930 480H1340V589', [(945, 473, 'confirmarReclamo, vencerPlazo / devolverComisión')]),
        ('M930 500H1310V589', [(945, 516, 'resolverReclamo [a favor del comprador]'), (945, 530, '/ devolverComisión')]),
        ('M770 615H1259', [(785, 632, 'comisiónPagada [sin pago anterior] / devolverComisión')]),
        ('M1130 220H1259', [(1195, 212, 'precioPagado', 'middle')]),
    ],
    extras=inicial(20, 220) + superestado(600, 50, 1130, 660, 'SinConcretar') + superestado(620, 95, 1110, 290, 'Reclamable'))

publicacion = svg(1160, 560,
    estados=[('PendienteDeColegio', 230, 190, 390, 230), ('Borrador', 230, 320, 390, 360), ('Disponible', 510, 80, 650, 120),
             ('Pausada', 510, 320, 650, 360), ('Reservado', 850, 80, 990, 120), ('Vendido', 850, 440, 990, 480), ('Baja', 370, 500, 510, 540)],
    transiciones=[
        ('M57 210H229', [(172, 190, 'publicar', 'end'), (172, 203, '[colegio nuevo]', 'end')]),
        ('M50 203V100H509', [(330, 93, 'publicar [colegio en la lista]', 'middle')]),
        ('M390 200L529 121', [(398, 152, 'resolverSolicitud', 'end'), (398, 166, '[aceptada o duplicada]', 'end')]),
        ('M310 230V319', [(302, 270, 'resolverSolicitud', 'end'), (302, 284, '[rechazada]', 'end')]),
        ('M390 340H440V240H560V121', [(448, 233, 'elegirColegio')]),
        ('M620 320V121', [(612, 285, 'volverAPublicar', 'end')]),
        ('M650 90H849', [(772, 83, 'reservar', 'middle')]),
        ('M850 110H651', [(720, 126, 'cancelar, avisarNoVino,'), (720, 140, 'vencerPlazo'), (720, 154, '[contacto sin ver]')]),
        ('M870 120V340H651', [(720, 300, 'reclamar,'), (720, 314, 'vencerPlazo'), (720, 328, '[contacto visto]')]),
        ('M950 120V439', [(958, 270, 'precioPagado,'), (958, 284, 'confirmarEntrega')]),
        ('M440 420V499', [(450, 470, 'darDeBaja')]),
    ],
    # superestado SinReserva: sus subestados heredan darDeBaja (Larman, fig. 29.5); "publicar" son dos
    # transiciones con guarda (fig. 29.4) que eligen el subestado según el colegio
    extras=inicial(50, 210) + superestado(180, 40, 700, 420, 'SinReserva'))

open(f'{DESTINO}/estados-operacion.svg', 'w', encoding='utf-8').write(operacion)
open(f'{DESTINO}/estados-publicacion.svg', 'w', encoding='utf-8').write(publicacion)
print('ok')
