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

# SinConcretar hereda precioPagado a todos sus subestados y Reclamable, reclamar a los suyos (Larman, fig. 29.5)
operacion = svg(1280, 620,
    estados=[('Pendiente', 100, 180, 220, 220), ('Confirmado', 400, 180, 520, 220), ('Vencido', 690, 130, 820, 170),
             ('NoVino', 690, 250, 820, 290), ('EnReclamo', 660, 400, 790, 440), ('Cancelado', 400, 530, 530, 570),
             ('Concretado', 1110, 180, 1250, 220), ('Reembolsado', 1110, 530, 1250, 570)],
    transiciones=[
        ('M27 200H99', [(63, 192, 'reservar', 'middle')]),
        ('M220 200H399', [(285, 192, 'comisiónPagada', 'middle')]),
        ('M160 180V30H1180V179', [(670, 23, 'confirmarEntrega [donación]', 'middle')]),
        ('M160 220V550H399', [(168, 542, 'cancelar, vencerPlazo')]),
        ('M420 180V140H490V179', [(405, 131, 'extenderPlazo [no extendida]')]),
        ('M520 190H590V150H689', [(600, 143, 'vencerPlazo')]),
        ('M520 210H590V270H689', [(600, 263, 'avisarNoVino')]),
        ('M745 330V399', [(753, 370, 'reclamar [en plazo]')]),
        ('M430 220V529', [(424, 372, 'cancelar', 'end'), (424, 386, '[comprador]', 'end')]),
        ('M490 220V480H1070V550H1109', [(498, 473, 'cancelar [vendedor] / devolverComisión')]),
        ('M720 440V540H531', [(728, 506, 'resolverReclamo'), (728, 520, '[a favor del vendedor]')]),
        ('M790 410H1215V529', [(905, 403, 'confirmarReclamo / devolverComisión')]),
        ('M790 430H1150V529', [(905, 446, 'resolverReclamo [a favor del'), (905, 460, 'comprador] / devolverComisión')]),
        ('M530 560H1109', [(545, 577, 'comisiónPagada [sin pago anterior] / devolverComisión')]),
        ('M890 200H1109', [(1000, 192, 'precioPagado', 'middle')]),
    ],
    extras=inicial(20, 200) + superestado(340, 60, 890, 600, 'SinConcretar') + superestado(360, 92, 870, 330, 'Reclamable'))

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
        ('M850 110H651', [(720, 126, 'cancelar, avisarNoVino,'), (720, 140, 'vencerPlazo'), (720, 154, '[comisión sin pagar]')]),
        ('M870 120V340H651', [(720, 300, 'reclamar,'), (720, 314, 'vencerPlazo'), (720, 328, '[comisión pagada]')]),
        ('M950 120V439', [(958, 270, 'precioPagado,'), (958, 284, 'confirmarEntrega [donación]')]),
        ('M440 420V499', [(450, 470, 'darDeBaja')]),
    ],
    # superestado SinReserva: sus subestados heredan darDeBaja (Larman, fig. 29.5); "publicar" son dos
    # transiciones con guarda (fig. 29.4) que eligen el subestado según el colegio
    extras=inicial(50, 210) + superestado(180, 40, 700, 420, 'SinReserva'))

open(f'{DESTINO}/estados-operacion.svg', 'w', encoding='utf-8').write(operacion)
open(f'{DESTINO}/estados-publicacion.svg', 'w', encoding='utf-8').write(publicacion)
print('ok')
