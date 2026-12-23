"""Diagrama de despliegue con la notación del TF de referencia: nodos como cubos anidados, unidos por
líneas rotuladas con el protocolo."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)

s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1270 770" font-family="Arial, Helvetica, sans-serif" font-size="15" fill="#111">',
     '<rect width="1270" height="770" fill="#fff"/>']
P = 12  # profundidad del cubo


def nodo(x, y, w, h, *renglones, centrado=True):
    s.append(f'<path d="M{x} {y}L{x+P} {y-P}H{x+w+P}V{y+h-P}L{x+w} {y+h}H{x}Z M{x+w} {y}L{x+w+P} {y-P}M{x} {y}H{x+w}V{y+h}" fill="#fff" stroke="#111" stroke-width="1.2"/>')
    y0 = y + h / 2 + 5 - 9 * (len(renglones) - 1) if centrado else y + 22
    for i, r in enumerate(renglones):
        tx, ancla = (x + w / 2, 'middle') if centrado else (x + 10, 'start')
        s.append(f'<text x="{tx}" y="{y0+18*i}" text-anchor="{ancla}" text-decoration="underline">{escape(r)}</text>')


def enlace(d, rotulo, x, y):
    s.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.1"/>')
    rotulos.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" stroke="#fff" stroke-width="6" paint-order="stroke">{escape(rotulo)}</text>')


rotulos = []
s.append('<g fill="none" stroke="#111" stroke-width="1.4"><circle cx="45" cy="305" r="11"/><path d="M45 316V350M22 326H68M45 350L28 376M45 350L62 376"/></g>'
         '<text x="45" y="396" text-anchor="middle">Usuario</text><path d="M72 345H125" stroke="#111"/>')
nodo(125, 250, 225, 200, '«device»', 'Dispositivo del usuario', centrado=False)
nodo(470, 130, 300, 480, 'Vercel', centrado=False)
nodo(960, 60, 280, 230, 'Supabase', centrado=False)
nodo(960, 335, 280, 105, 'Georef (datos.gob.ar)', centrado=False)
nodo(960, 490, 280, 260, 'Mercado Pago', centrado=False)

enlace('M330 335H410V215H510', 'HTTPS', 410, 275)                # descarga la aplicación y llama a /api en el mismo dominio
enlace('M620 240V350', 'HTTPS (/api)', 620, 297)                # Vercel reenvía /api/* al backend (decisión 006)
enlace('M620 440V530', 'HTTPS', 620, 485)                       # el cron llama a GET /vencer
enlace('M730 370H850V125H990', 'HTTPS', 910, 125)               # el backend firma las URL de subida
enlace('M730 390H880V230H990', 'TCP/IP', 925, 230)              # el backend consulta la base
enlace('M730 410H990', 'HTTPS', 915, 410)                       # el backend ubica la localidad del vendedor
enlace('M730 425H880V545H990', 'HTTPS', 925, 545)               # el backend crea preferencias y QR, consulta y devuelve
enlace('M730 437H850V570H990', 'HTTPS (webhooks)', 860, 595)    # Mercado Pago avisa los pagos
enlace('M305 350V40H1100V110', 'HTTPS', 640, 40)                # el navegador sube y muestra las fotos
enlace('M250 400V640H990', 'HTTPS', 640, 640)                   # el vendedor autoriza a CVD
enlace('M210 400V710H990', 'HTTPS', 640, 710)                   # el comprador paga la comisión

nodo(150, 310, 180, 115, '«browser»', 'Navegador', '«React App»', 'Frontend')
nodo(510, 180, 220, 65, '«archivos estáticos»', 'Frontend compilado')
nodo(510, 350, 220, 95, '«función serverless»', 'Backend', 'Python + FastAPI')
nodo(510, 530, 220, 60, '«planificador»', 'Vercel Cron')
nodo(990, 100, 220, 60, '«almacenamiento»', 'Storage')
nodo(990, 205, 220, 60, '«database»', 'PostgreSQL')
nodo(990, 377, 220, 45, 'API Georef')
nodo(990, 530, 220, 50, 'API de pagos')
nodo(990, 615, 220, 45, 'Autorización')
nodo(990, 690, 220, 45, 'Checkout Pro')
s += rotulos + ['</svg>']
open(f'{DESTINO}/despliegue.svg', 'w', encoding='utf-8').write('\n'.join(s))
print('ok')
