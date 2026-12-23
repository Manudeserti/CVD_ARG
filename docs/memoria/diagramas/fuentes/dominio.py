"""Modelo del dominio con la notación del TF de referencia: conceptos en cajas grises, sin atributos,
asociaciones con verbo y multiplicidad, y «es» para los subtipos."""
import sys
from pathlib import Path

DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)
W, H = 150, 60

CAJAS = {
    'Acción de\nadministrador': (40, 30), 'Usuario': (290, 30), 'Solicitud de\ncolegio': (540, 30),
    'Localidad': (790, 30), 'Provincia': (1040, 30),
    'Pedido de\narrepentimiento': (40, 190), 'Institución': (790, 190), 'Cuenta de\nMercado Pago': (1040, 190),
    'Operación': (40, 350), 'Publicación': (540, 350), 'Foto': (1040, 350),
    'Venta': (440, 510), 'Donación': (640, 510),
    'Pago': (40, 670), 'Reclamo': (290, 670), 'Mercado Pago': (40, 830),
}

# (recorrido, [(texto, x, y, alineación), ...]): verbo y multiplicidades junto a cada extremo
ASOCIACIONES = [
    ('M290 60H190', [('registra', 240, 52, 'middle'), ('1', 282, 78, 'end'), ('*', 198, 78, 'start')]),
    ('M440 60H540', [('pide', 490, 52, 'middle'), ('1', 448, 78, 'start'), ('*', 532, 78, 'end')]),
    ('M690 60H790', [('ubicada en', 740, 52, 'middle'), ('*', 698, 78, 'start'), ('1', 782, 78, 'end')]),
    ('M940 60H1040', [('pertenece a', 990, 52, 'middle'), ('1..*', 948, 78, 'start'), ('1', 1032, 78, 'end')]),
    ('M865 90V190', [('ubicada en', 873, 145, 'start'), ('1', 873, 106, 'start'), ('*', 873, 184, 'start')]),
    ('M320 90V220H190', [('atiende', 255, 238, 'middle'), ('0..1', 284, 106, 'start'), ('*', 198, 214, 'start')]),
    ('M360 90V300H115V350', [('realiza', 240, 292, 'middle'), ('1', 368, 106, 'start'), ('*', 123, 344, 'start')]),
    ('M410 90V320H595V350', [('publica', 500, 312, 'middle'), ('1', 418, 106, 'start'), ('*', 603, 344, 'start')]),
    ('M640 90V350', [('espera', 648, 220, 'start'), ('0..1', 648, 106, 'start'), ('1', 648, 344, 'start')]),
    ('M690 365H865V250', [('corresponde a', 873, 315, 'start'), ('*', 698, 358, 'start'), ('0..1', 873, 266, 'start')]),
    ('M690 395H1040', [('tiene', 960, 413, 'middle'), ('1', 698, 388, 'start'), ('0..5', 1032, 388, 'end')]),
    ('M190 380H540', [('reserva', 365, 372, 'middle'), ('*', 198, 372, 'start'), ('1', 532, 372, 'end')]),
    ('M615 410V460H515V510', [('es', 523, 492, 'start')]),
    ('M615 460H715V510', [('es', 723, 492, 'start')]),
    ('M70 410V670', [('comisión', 62, 535, 'end'), ('pagada con', 62, 550, 'end'), ('0..1', 62, 426, 'end'), ('0..1', 62, 664, 'end')]),
    ('M160 410V670', [('precio', 168, 535, 'start'), ('pagado con', 168, 550, 'start'), ('0..1', 168, 426, 'start'), ('0..1', 168, 664, 'start')]),
    ('M115 730V830', [('procesado por', 123, 785, 'start'), ('*', 123, 746, 'start'), ('1', 123, 824, 'start')]),
    ('M190 400H365V670', [('origina', 373, 540, 'start'), ('1', 198, 416, 'start'), ('0..1', 373, 664, 'start')]),
    ('M440 700H1115V410', [('muestra', 780, 692, 'middle'), ('0..1', 448, 692, 'start'), ('0..1', 1123, 426, 'start')]),
    ('M365 30V12H1235V220H1190', [('cobra con', 790, 6, 'middle'), ('1', 373, 26, 'start'), ('0..1', 1196, 214, 'start')]),
]

s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1360 930" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#111">',
     '<rect width="1360" height="930" fill="#fff"/>', '<g transform="translate(100 20)">']
for d, textos in ASOCIACIONES:
    s.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.1"/>')
    for t, x, y, a in textos:
        s.append(f'<text x="{x}" y="{y}" text-anchor="{a}" stroke="#fff" stroke-width="4" paint-order="stroke">{t}</text>')
for nombre, (x, y) in CAJAS.items():
    s.append(f'<rect x="{x}" y="{y}" width="{W}" height="{H}" fill="#eeeeee" stroke="#36393d" stroke-width="1.2"/>')
    renglones = nombre.split('\n')
    for i, r in enumerate(renglones):
        yy = y + H / 2 + 5 + (i - (len(renglones) - 1) / 2) * 16
        s.append(f'<text x="{x + W / 2}" y="{yy}" text-anchor="middle" font-size="13" font-weight="700">{r}</text>')
s += ['</g>', '</svg>']
open(f'{DESTINO}/modelo-del-dominio.svg', 'w', encoding='utf-8').write('\n'.join(s))
print('ok')
