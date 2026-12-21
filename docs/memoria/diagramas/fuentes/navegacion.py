"""Diagrama de estados de la navegación entre pantallas (Larman, cap. 29). Rutas de frontend/src/main.tsx."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)

# La columna izquierda (bienvenida y cuenta) ocupa hasta x = 400; ConMenu y lo que está a su derecha
# se dibujan con sus coordenadas de siempre, corridas DX hacia la derecha
DX = 120

s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1330 790" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#111">',
     '<defs><marker id="f" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#111" stroke-width="1.2"/></marker></defs>',
     '<rect width="1330" height="790" fill="#fff"/>']


def estado(x0, y0, x1, y1, nombre):
    s.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="14" fill="#fff" stroke="#111" stroke-width="1.2"/>')
    s.append(f'<text x="{(x0+x1)/2}" y="{(y0+y1)/2+4}" text-anchor="middle">{escape(nombre)}</text>')


def superestado(x0, y0, x1, y1, nombre):
    s.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="18" fill="none" stroke="#111" stroke-width="1.2"/>')
    s.append(f'<text x="{x0+12}" y="{y0+20}" font-weight="700">{escape(nombre)}</text>')


def t(d, *etiquetas):
    s.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.1" marker-end="url(#f)"/>')
    for x, y, texto, *a in etiquetas:
        s.append(f'<text x="{x}" y="{y}" font-size="11" text-anchor="{a[0] if a else "start"}">{escape(texto)}</text>')


def inicial(x, y):
    s.append(f'<circle cx="{x}" cy="{y}" r="7" fill="#111"/>')


# --- Columna izquierda: estado inicial, bienvenida y cuenta ---
# Del estado inicial salen dos transiciones con guarda (Larman, fig. 29.4): primera visita o no
inicial(30, 60)
t('M30 67V99', (36, 88, '[primera visita]'))
t(f'M37 60H{330+DX}V80H{379+DX}', (230, 54, '[ya la vio]', 'middle'))

# superestado Bienvenida con el buscador y la cuenta anidados (estados anidados, fig. 29.5)
superestado(10, 100, 300, 420, 'Bienvenida')
inicial(40, 150)
estado(60, 133, 220, 167, 'Buscador')
t('M47 150H59')
t(f'M180 133V90H{379+DX}', (186, 122, 'verArtículos'))

superestado(25, 200, 290, 405, 'Cuenta')
estado(60, 235, 220, 270, 'PestañaIngresar')
estado(60, 335, 220, 370, 'PestañaCrearCuenta')
t('M205 167V234', (199, 190, 'yaTengoCuenta', 'end'))
t('M110 200V168', (104, 190, 'volverAlInicio', 'end'))  # sale del borde: vale desde las dos pestañas
t('M220 160H260V352H221')  # registrarse; la etiqueta va girada junto al tramo vertical
s.append('<text x="254" y="330" font-size="11" transform="rotate(-90 254 330)">registrarse</text>')
t('M110 270V334')
t('M150 334V271', (156, 306, 'cambiarPestaña'))
# Al ingresar o crear la cuenta se sigue al catálogo: una transición con dos eventos, uno por pestaña
t(f'M290 300H315V100H{379+DX}', (321, 200, 'ingresar,'), (321, 213, 'crearCuenta'))

# Ingresar y Registro: los pide una acción sin sesión y al terminar vuelven a donde estaba.
# Larman no usa el pseudo-estado de historia; la vuelta se aclara con una nota (fig. 29.1)
estado(20, 470, 150, 510, 'Ingresar')
estado(20, 600, 150, 640, 'Registro')
t(f'M{280+DX} 440H85V469', (230, 455, 'pedirIngreso'), (230, 467, '[sin sesión]'))
t(f'M150 500H{279+DX}', (156, 494, 'ingresar'))
t(f'M150 620H370V530H{279+DX}', (156, 614, 'crearCuenta'))
s.append('<path d="M190 528H320L330 538V588H190Z" fill="#fff" stroke="#111"/><path d="M320 528V538H330" fill="none" stroke="#111"/>')
for i, linea in enumerate(['vuelve a la pantalla', 'desde la que se pidió', 'el ingreso']):
    s.append(f'<text x="200" y="{546+i*14}" font-size="11">{linea}</text>')
s.append('<path d="M260 528V504M260 588V616" fill="none" stroke="#111" stroke-dasharray="3 3"/>')
s.append('<circle cx="260" cy="501" r="3" fill="#fff" stroke="#111"/><circle cx="260" cy="619" r="3" fill="#fff" stroke="#111"/>')
t('M50 510V599', (56, 556, 'irARegistro'))
t('M130 599V511', (136, 585, 'irAIngresar'))

# --- ConMenu y lo que queda a su derecha, con las coordenadas de siempre ---
s.append(f'<g transform="translate({DX},0)">')
# superestado: pantallas con el menú; sus subestados heredan las transiciones del menú (fig. 29.5)
s.append('<rect x="280" y="30" width="600" height="710" rx="18" fill="none" stroke="#111" stroke-width="1.2"/>')
s.append('<text x="292" y="50" font-weight="700">ConMenu</text>')

estado(380, 70, 520, 110, 'Catálogo')
estado(620, 70, 760, 110, 'Detalle')
estado(380, 200, 520, 240, 'MisPublicaciones')
estado(620, 330, 760, 370, 'Cobros')
estado(380, 330, 520, 370, 'Publicar')
estado(380, 460, 520, 500, 'Operaciones')
estado(620, 460, 760, 500, 'Operación')
estado(930, 440, 1090, 480, 'MercadoPago')
estado(930, 560, 1090, 600, 'Escanear')

# menú: transiciones que salen del borde del superestado
t('M450 30V69', (456, 54, 'irACatálogo'))
t('M280 220H379', (286, 214, 'irAMisArtículos'))
t('M280 345H379', (286, 339, 'irAPublicar'))
t('M280 480H379', (286, 474, 'irAOperaciones'))

# dentro del menú
t('M520 90H619', (570, 84, 'abrirArtículo', 'middle'))
t('M760 90H850V420H690V459', (700, 414, 'reservar [con sesión]'))
t('M505 240L640 329', (588, 285, 'irACobros'))
t('M520 340H619', (571, 334, 'vincularCuenta', 'middle'))
t('M620 362H521', (571, 376, 'publicar', 'middle'))
t('M450 330V241', (456, 290, 'publicar'))
t('M520 480H619', (570, 474, 'abrirOperación', 'middle'))

# fuera del menú
t('M760 340H1020V439', (892, 334, 'autorizar'))
t('M990 440V360H761', (892, 354, 'volver'))
t('M760 462H929', (822, 456, 'pagarComisión', 'middle'))
t('M930 478H761', (845, 494, 'volver', 'middle'))
t('M670 500V585H929', (676, 545, 'escanear [vendedor]'))
t('M960 560V525H720V501', (840, 519, 'volver', 'middle'))
t('M1060 600V615H450V501', (755, 609, 'verOperaciones', 'middle'))

# cuenta y pie: Mi cuenta está en el menú; Privacidad, Arrepentimiento y Ayuda, en el pie de todas las pantallas
estado(300, 650, 420, 690, 'MiCuenta')
estado(440, 650, 560, 690, 'Privacidad')
estado(580, 650, 720, 690, 'Arrepentimiento')
estado(740, 650, 860, 690, 'Ayuda')
t('M360 740V691', (366, 722, 'irAMiCuenta'), (366, 734, '[con sesión]'))
t('M500 740V691', (506, 728, 'irAPrivacidad'))
t('M650 740V691', (656, 728, 'irAArrepentimiento'))
t('M800 740V691', (806, 728, 'irAAyuda'))
s.append('<path d="M900 655H1150L1160 665V715H900Z" fill="#fff" stroke="#111"/><path d="M1150 655V665H1160" fill="none" stroke="#111"/>')
for i, linea in enumerate(['el pie también está en la', 'Bienvenida y en las pantallas', 'del administrador']):
    s.append(f'<text x="910" y="{673+i*14}" font-size="11">{linea}</text>')
s.append('<path d="M900 685H861" fill="none" stroke="#111" stroke-dasharray="3 3"/>')

# ConMenuAdmin: el administrador solo gestiona y tiene su propio menú. Con su sesión, cualquier
# pantalla de ConMenu lo lleva a Solicitudes (SinAdmin en main.tsx)
s.append('<rect x="920" y="30" width="270" height="280" rx="18" fill="none" stroke="#111" stroke-width="1.2"/>')
s.append('<text x="932" y="50" font-weight="700">ConMenuAdmin</text>')
estado(1040, 80, 1170, 115, 'Solicitudes')
estado(1040, 165, 1170, 200, 'Reclamos')
estado(1040, 235, 1170, 270, 'Registro')
t('M920 106H1039', (926, 100, 'irASolicitudes'))
t('M920 191H1039', (926, 185, 'irAReclamos'))
t('M920 261H1039', (926, 255, 'irARegistro'))
t('M880 140H900V62H1105V79', (906, 135, '[admin]'))
s.append('</g>')

s.append('</svg>')
open(f'{DESTINO}/navegacion.svg', 'w', encoding='utf-8').write('\n'.join(s))
print('ok')
