"""Modelo de datos en notación entidad-relación de Chen: entidades, atributos (clave subrayada) y relaciones
con su cardinalidad. Una entidad por tabla de schema.sql; las claves ajenas se muestran como relaciones."""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)

ANCHO, ALTO = 1960, 1360
lineas, formas = [], []  # las líneas van debajo: las formas, con relleno, tapan su tramo interior
EW, EH = 190, 46  # tamaño de una entidad
ent = {}


def entidad(clave, nombre, x, y, debil=False):
    ent[clave] = (x, y)
    formas.append(f'<rect x="{x-EW/2}" y="{y-EH/2}" width="{EW}" height="{EH}" fill="#dae8fc" stroke="#111" stroke-width="1.3"/>')
    if debil:  # entidad débil: rectángulo doble
        formas.append(f'<rect x="{x-EW/2+4}" y="{y-EH/2+4}" width="{EW-8}" height="{EH-8}" fill="none" stroke="#111"/>')
    formas.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-weight="700" font-size="14">{escape(nombre)}</text>')


def atributos(clave, nombres, desde, hasta, rx, ry):
    """Atributos sobre un arco alrededor de la entidad, entre los ángulos desde y hasta (grados; 0 = derecha,
    90 = abajo). Se ubican en orden, cada uno en el primer ángulo en que no toca a los anteriores, y el conjunto
    se centra en el arco. Un nombre que empieza con '_' es clave (subrayado); con '*', multivaluado (elipse doble)."""
    cx, cy = ent[clave]
    caja = lambda a, n: (cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)), radio(n))
    choca = lambda p, q: abs(p[0] - q[0]) < p[2] + q[2] + 8 and abs(p[1] - q[1]) < 2 * 16 + 6

    def ubicar(a):
        angulos, puestas = [], []
        for n in nombres:
            while any(choca(caja(a, n), q) for q in puestas):
                a += 0.5
            angulos.append(a); puestas.append(caja(a, n))
        return angulos

    # el comienzo que deja el mismo margen a los dos lados; no se rota después, porque se volverían a pisar
    pruebas = [ubicar(desde + d / 2) for d in range(int(2 * (hasta - desde)))]
    pruebas = [p for p in pruebas if p[-1] <= hasta]
    assert pruebas, f'{clave}: no entran los atributos'
    for a, n in zip(min(pruebas, key=lambda p: abs((p[0] - desde) - (hasta - p[-1]))), nombres):
        x, y, _ = caja(a, n)
        elipse(round(x), round(y), n, cx, cy)


def radio(n):
    return len(n.lstrip('_*')) * 3.6 + 16


def elipse(x, y, n, cx, cy):
    clave, multi = n.startswith('_'), n.startswith('*')
    texto = n.lstrip('_*')
    rx, ry = radio(n), 16
    lineas.append(f'<path d="M{cx} {cy}L{x} {y}" stroke="#555" stroke-width="1"/>')
    formas.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#d5e8d4" stroke="#555"/>')
    if multi:  # atributo multivaluado: elipse doble
        formas.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx-4}" ry="{ry-4}" fill="none" stroke="#555"/>')
    sub = ' text-decoration="underline"' if clave else ''
    formas.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" font-size="12"{sub}>{escape(texto)}</text>')


def borde(cx, cy, px, py):
    """Punto donde el segmento del centro de la entidad hacia (px, py) sale del rectángulo."""
    dx, dy = px - cx, py - cy
    t = min(EW / 2 / abs(dx) if dx else 1e9, EH / 2 / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t, math.hypot(dx, dy)


def relacion(nombre, a, card_a, x, y, b, card_b, identificadora=False, por_a=(), por_b=()):
    """Rombo en (x, y) unido a las entidades a y b; por_a/por_b son quiebres opcionales del recorrido."""
    w, h = max(118, len(nombre) * 9 + 50), 58
    for clave, card, quiebres in ((a, card_a, por_a), (b, card_b, por_b)):
        cx, cy = ent[clave]
        puntos = [(cx, cy), *quiebres, (x, y)]
        lineas.append('<path d="M' + 'L'.join(f'{px} {py}' for px, py in puntos) + '" fill="none" stroke="#111" stroke-width="1.6"/>')
        px, py = puntos[1]
        bx, by, largo = borde(cx, cy, px, py)
        ux, uy = (px - cx) / largo, (py - cy) / largo
        lx, ly = bx + ux * 18 - uy * 13, by + uy * 18 + ux * 13
        formas.append(f'<text x="{lx}" y="{ly+5}" text-anchor="middle" font-weight="700" font-size="13">{card}</text>')
    rombo = lambda m: f'M{x} {y-h/2+m}L{x+w/2-m*1.8} {y}L{x} {y+h/2-m}L{x-w/2+m*1.8} {y}Z'
    formas.append(f'<path d="{rombo(0)}" fill="#f8cecc" stroke="#b85450" stroke-width="1.3"/>')
    if identificadora:  # relación identificadora de la entidad débil: rombo doble
        formas.append(f'<path d="{rombo(5)}" fill="none" stroke="#b85450"/>')
    formas.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-weight="700" font-size="13">{escape(nombre)}</text>')


# ---- Entidades: una por tabla ----
entidad('S', 'solicitudes_institucion', 470, 250)
entidad('P', 'publicaciones', 1110, 250)
entidad('I', 'instituciones', 1640, 250)
entidad('U', 'usuarios', 470, 640)
entidad('T', 'transacciones_escrow', 1110, 840)
entidad('C', 'cuentas_mp', 300, 1090, debil=True)
entidad('A', 'acciones_admin', 720, 1090)
entidad('R', 'reclamos', 1110, 1200)
entidad('D', 'pedidos_arrepentimiento', 1700, 1080)  # sin claves ajenas: lo pide un visitante con su correo

# ---- Atributos: las columnas que no son claves ajenas ----
atributos('S', ['_id', 'nombre', 'ciudad', 'provincia', 'estado', 'fecha_creacion'], 195, 345, 230, 150)
atributos('P', ['*imagenes_urls', 'descripcion', '_id', 'titulo', 'categoria', 'talle', 'tipo', 'precio', 'estado',
                'aviso', 'fecha_publicacion'], 190, 350, 330, 205)
atributos('I', ['_id', 'nombre', 'ciudad', 'provincia', 'fecha_creacion'], -70, 70, 210, 150)
atributos('U', ['bloqueado_hasta', 'intentos_fallidos', 'fecha_registro', 'rol', 'telefono', 'password_hash', 'apellido',
                'nombre', 'email', '_id', 'acepto_privacidad_en', 'borrado_en'], 129, 260, 300, 270)  # de abajo hacia arriba
atributos('T', ['_id', 'monto', 'comision_plataforma', 'id_pago_externo', 'estado_pago', 'qr_token', 'fecha_creacion',
                'fecha_cierre', 'vence_el', 'extendida', 'contacto_visto_en', 'orden_id', 'orden_qr', 'orden_vence'],
          -62, 68, 330, 290)
atributos('C', ['access_token', 'refresh_token', 'token_vence', 'caja_id', 'fecha_vinculacion'], 15, 175, 200, 100)
atributos('A', ['_id', 'accion', 'detalle', 'fecha'], 35, 145, 150, 90)
atributos('D', ['_id', 'codigo', 'email', 'detalle', 'fecha', 'atendido_en', 'respuesta'], 0, 360, 220, 120)
atributos('R', ['_id', 'motivo', 'detalle', 'foto', 'respuesta', 'devuelta', 'fecha_creacion', 'fecha_respuesta',
                'fecha_resolucion'], -40, 165, 300, 110)

# ---- Relaciones: una por clave ajena ----
relacion('pide', 'S', '1', 790, 250, 'P', '1')
relacion('pertenece', 'P', 'N', 1390, 250, 'I', '1')
relacion('solicita', 'U', '1', 470, 445, 'S', 'N')
relacion('publica', 'U', '1', 780, 565, 'P', 'N')
relacion('tiene', 'P', '1', 1110, 540, 'T', 'N')
relacion('vende', 'U', '1', 820, 700, 'T', 'N')
relacion('compra', 'U', '1', 820, 900, 'T', 'N')
relacion('vincula', 'U', '1', 360, 880, 'C', '1', identificadora=True)
relacion('registra', 'U', '1', 620, 910, 'A', 'N')
relacion('genera', 'T', '1', 1110, 1020, 'R', '1')

s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO} {ALTO}" font-family="Arial, Helvetica, sans-serif" fill="#111">',
     f'<rect width="{ANCHO}" height="{ALTO}" fill="#fff"/>', *lineas, *formas, '</svg>']
open(f'{DESTINO}/modelo-de-datos.svg', 'w', encoding='utf-8').write('\n'.join(s))
print('ok')
