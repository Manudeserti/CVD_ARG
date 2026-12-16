"""Genera los diagramas de secuencia de la memoria con la notación de Larman (cap. 15).

Las instancias llevan el nombre subrayado (fig. 15.5). Los módulos de Python, que se usan
llamando a sus funciones, se dibujan como clases sin subrayar (fig. 15.27).
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Por defecto escribe en docs/memoria/diagramas; se puede pasar otra carpeta como argumento
DESTINO = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent)

AW = 5  # medio ancho de la caja de activación


def diagrama(participantes, alto, activaciones, mensajes, notas=(), marcos=(), ancho=1100):
    X = {k: x for k, x, *_ in participantes}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#111">',
         '<defs><marker id="llena" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0 1L9 5L0 9Z" fill="#111"/></marker>',
         '<marker id="abierta" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#111" stroke-width="1.1"/></marker></defs>',
         f'<rect width="{ancho}" height="{alto}" fill="#fff"/>']
    for k, x, nombre, subrayado in participantes:
        deco = ' text-decoration="underline"' if subrayado else ''
        if k == 'actor':
            s.append(f'<g fill="none" stroke="#111" stroke-width="1.4"><circle cx="{x}" cy="16" r="8"/><path d="M{x} 24V42M{x-12} 30H{x+12}M{x} 42L{x-10} 56M{x} 42L{x+10} 56"/></g>')
            s.append(f'<text x="{x}" y="72" text-anchor="middle"{deco}>{escape(nombre)}</text>')
            y0 = 78
        else:
            s.append(f'<rect x="{x-80}" y="30" width="160" height="32" fill="#fff" stroke="#111" stroke-width="1.2"/>')
            s.append(f'<text x="{x}" y="51" text-anchor="middle"{deco}>{escape(nombre)}</text>')
            y0 = 62
        s.append(f'<path d="M{x} {y0}V{alto-10}" stroke="#111" stroke-dasharray="4 4"/>')
    for (x0, y0, x1, y1, etiqueta) in marcos:
        s.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="none" stroke="#111"/>')
        s.append(f'<text x="{x1-6}" y="{y1-6}" text-anchor="end">{escape(etiqueta)}</text>')
    for (k, y0, y1, *desv) in activaciones:
        x = X[k] + (desv[0] if desv else 0)
        s.append(f'<rect x="{x-AW}" y="{y0}" width="{2*AW}" height="{y1-y0}" fill="#fff" stroke="#111"/>')
    for tipo, a, b, y, texto, *desv in mensajes:
        if tipo == 'self':
            x = X[a] + AW
            s.append(f'<path d="M{x} {y}H{x+40}V{y+18}H{x+10}" fill="none" stroke="#111" marker-end="url(#llena)"/>')
            s.append(f'<text x="{x+46}" y="{y+13}">{escape(texto)}</text>')
            continue
        xa, xb = X[a] + (desv[0] if desv else 0), X[b]
        sentido = 1 if xb > xa else -1
        ini = xa + sentido * (AW if a != 'actor' else 0)
        fin = xb - sentido * (AW if b != 'actor' else 0)
        estilo = 'stroke-dasharray="6 4" marker-end="url(#abierta)"' if tipo == 'ret' else 'marker-end="url(#llena)"'
        s.append(f'<path d="M{ini} {y}H{fin}" stroke="#111" {estilo}/>')
        renglones = texto.split('\n')
        for i, r in enumerate(renglones):
            s.append(f'<text x="{(xa+xb)/2}" y="{y-5-14*(len(renglones)-1-i)}" text-anchor="middle">{escape(r)}</text>')
    for (x, y, w, lineas, ancla) in notas:
        h = 10 + 15 * len(lineas)
        s.append(f'<path d="M{x} {y}H{x+w-10}L{x+w} {y+10}V{y+h}H{x}Z M{x+w-10} {y}V{y+10}H{x+w}" fill="#fff" stroke="#111"/>')
        for i, l in enumerate(lineas):
            s.append(f'<text x="{x+6}" y="{y+17+15*i}" font-size="11">{escape(l)}</text>')
        if ancla:
            borde = x + w if ancla[0] > x + w else x
            s.append(f'<path d="M{borde} {y+h/2}L{ancla[0]} {ancla[1]}" stroke="#111" stroke-dasharray="3 3"/>')
    s.append('</svg>')
    return '\n'.join(s)


pago = diagrama(
    [('actor', 60, ': Comprador', True), ('pant', 230, ':PantallaDeOperación', True),
     ('trans', 420, 'transaccion_router', False), ('webhook', 610, 'pago_router', False),
     ('pagos', 800, 'pagos', False), ('mp', 990, ':MercadoPago', True)],
    780,
    activaciones=[('pant', 90, 340), ('pant', 630, 745), ('trans', 120, 315), ('trans', 675, 700),
                  ('webhook', 400, 600), ('pagos', 210, 290), ('pagos', 430, 455), ('pagos', 485, 560),
                  ('mp', 240, 265), ('mp', 370, 400), ('mp', 510, 535), ('mp', 625, 635)],
    mensajes=[('msg', 'actor', 'pant', 90, 'pagar()'),
              ('msg', 'pant', 'trans', 120, 'iniciar_pago(id)'),
              ('msg', 'trans', 'pagos', 210, 'crear_preferencia(id, título, comisión)'),
              ('msg', 'pagos', 'mp', 240, 'crearPreferencia(preferencia)'),
              ('ret', 'mp', 'pagos', 265, 'initPoint'),
              ('ret', 'pagos', 'trans', 290, 'urlDePago'),
              ('ret', 'trans', 'pant', 315, 'urlDePago'),
              ('ret', 'pant', 'actor', 340, 'urlDePago'),
              ('msg', 'actor', 'mp', 370, 'pagar(medioDePago)'),
              ('msg', 'mp', 'webhook', 400, 'webhook_mercadopago(aviso)'),
              ('msg', 'webhook', 'pagos', 430, 'firma_valida(firma, idAviso, idPago)'),
              ('ret', 'pagos', 'webhook', 455, 'verdadero'),
              ('msg', 'webhook', 'pagos', 485, 'obtener_pago(idPago)'),
              ('msg', 'pagos', 'mp', 510, 'consultarPago(idPago)'),
              ('ret', 'mp', 'pagos', 535, 'pago'),
              ('ret', 'pagos', 'webhook', 560, 'pago'),
              ('msg', 'mp', 'pant', 630, 'volver(idOperación)'),
              ('msg', 'pant', 'trans', 675, 'obtener_mis_transacciones()'),
              ('ret', 'trans', 'pant', 700, 'operaciones'),
              ('ret', 'pant', 'actor', 745, 'comisión pagada')],
    notas=[(437, 565, 160, ['Si el pago está aprobado,', 'la registra como confirmada.'], (605, 585))],
    marcos=[(150, 650, 595, 720, '* [cada 3 s, hasta 10 veces, mientras siga pendiente]')])

cobrar = diagrama(
    [('actor', 50, ': Vendedor', True), ('pant', 200, ':PantallaDeOperación', True),
     ('trans', 395, 'transaccion_router', False), ('webhook', 590, 'pago_router', False), ('cuentas', 770, 'cuentas', False),
     ('pagos', 950, 'pagos', False), ('mp', 1140, ':MercadoPago', True)],
    860, ancho=1240,
    activaciones=[('pant', 90, 340), ('pant', 715, 835), ('trans', 120, 315), ('trans', 645, 685), ('trans', 765, 790),
                  ('webhook', 400, 710), ('cuentas', 155, 180), ('cuentas', 490, 515), ('pagos', 215, 290), ('pagos', 435, 460),
                  ('pagos', 545, 615), ('mp', 240, 265), ('mp', 385, 400), ('mp', 570, 595)],
    mensajes=[('msg', 'actor', 'pant', 90, 'generarCódigo()'),
              ('msg', 'pant', 'trans', 120, 'generar_qr_de_cobro(id)'),
              ('msg', 'trans', 'cuentas', 155, 'obtener(idVendedor)'),
              ('ret', 'cuentas', 'trans', 180, 'token, caja'),
              ('msg', 'trans', 'pagos', 215, 'crear_orden_qr(token, caja, id, precio)'),
              ('msg', 'pagos', 'mp', 240, 'crearOrden(orden)'),
              ('ret', 'mp', 'pagos', 265, 'idOrden, qr'),
              ('ret', 'pagos', 'trans', 290, 'idOrden, qr'),
              ('ret', 'trans', 'pant', 315, 'qr'),
              ('ret', 'pant', 'actor', 340, 'código QR'),
              ('msg', 'mp', 'webhook', 400, 'webhook_qr(aviso)'),
              ('msg', 'webhook', 'pagos', 435, 'firma_valida(firma, idAviso, idOrden)'),
              ('ret', 'pagos', 'webhook', 460, 'verdadero'),
              ('msg', 'webhook', 'cuentas', 490, 'obtener(idVendedor)'),
              ('ret', 'cuentas', 'webhook', 515, 'token, caja'),
              ('msg', 'webhook', 'pagos', 545, 'obtener_orden(token, idOrden)'),
              ('msg', 'pagos', 'mp', 570, 'consultarOrden(idOrden)'),
              ('ret', 'mp', 'pagos', 595, 'orden'),
              ('ret', 'pagos', 'webhook', 615, 'orden'),
              ('msg', 'webhook', 'trans', 645, 'registrar_cobro(id, precio, orden)'),
              ('ret', 'trans', 'webhook', 685, 'cobrado'),
              ('msg', 'pant', 'trans', 765, 'obtener_mis_transacciones()'),
              ('ret', 'trans', 'pant', 790, 'operaciones'),
              ('ret', 'pant', 'actor', 835, 'pago recibido')],
    notas=[(850, 320, 265, ['El Comprador lee el código y paga el precio', 'en Mercado Pago, fuera del sistema.'], (1140, 384)),
           (212, 620, 168, ['Si la orden está pagada, es', 'de esa operación y por ese', 'precio, registra la operación', 'como concretada y el', 'artículo como vendido.'], (390, 663))],
    marcos=[(120, 735, 510, 812, '* [cada 5 s, hasta que se concrete]')])

vincular = diagrama(
    [('actor', 50, ': Vendedor', True), ('pant', 210, ':PantallaDeCobros', True), ('cobro', 420, 'cobro_router', False),
     ('pagos', 630, 'pagos', False), ('geo', 840, ':Georef', True), ('mp', 1050, ':MercadoPago', True)],
    760, ancho=1150,
    activaciones=[('pant', 90, 300), ('pant', 375, 735), ('cobro', 120, 284), ('cobro', 405, 710), ('pagos', 150, 225),
                  ('pagos', 244, 270), ('pagos', 435, 490), ('pagos', 515, 570), ('pagos', 602, 675), ('geo', 175, 200),
                  ('geo', 535, 555), ('mp', 335, 380), ('mp', 455, 475), ('mp', 612, 632), ('mp', 646, 666)],
    mensajes=[('msg', 'actor', 'pant', 90, 'vincular(lugar)'),
              ('msg', 'pant', 'cobro', 120, 'empezar_vinculacion(lugar)'),
              ('msg', 'cobro', 'pagos', 150, 'ubicar(provincia, localidad)'),
              ('msg', 'pagos', 'geo', 175, 'buscarLocalidad(lugar)'),
              ('ret', 'geo', 'pagos', 200, 'centro'),
              ('ret', 'pagos', 'cobro', 225, 'centro'),
              ('msg', 'cobro', 'pagos', 248, 'url_autorizacion(state)'),
              ('ret', 'pagos', 'cobro', 268, 'urlDeAutorización'),
              ('ret', 'cobro', 'pant', 284, 'urlDeAutorización'),
              ('ret', 'pant', 'actor', 300, 'urlDeAutorización'),
              ('msg', 'actor', 'mp', 335, 'autorizar()'),
              ('msg', 'mp', 'pant', 378, 'volver(código, state)'),
              ('msg', 'pant', 'cobro', 405, 'terminar_vinculacion(código, state)'),
              ('msg', 'cobro', 'pagos', 435, 'pedir_token(código)'),
              ('msg', 'pagos', 'mp', 455, 'cambiarCódigoPorToken(código)'),
              ('ret', 'mp', 'pagos', 475, 'token'),
              ('ret', 'pagos', 'cobro', 490, 'token'),
              ('msg', 'cobro', 'pagos', 515, 'ubicar(provincia, localidad)'),
              ('msg', 'pagos', 'geo', 535, 'buscarLocalidad(lugar)'),
              ('ret', 'geo', 'pagos', 555, 'centro'),
              ('ret', 'pagos', 'cobro', 570, 'centro'),
              ('msg', 'cobro', 'pagos', 602, 'crear_caja(token, idUsuario,\nprovincia, localidad, centro)'),
              ('msg', 'pagos', 'mp', 614, 'crearSucursal(lugar, centro)'),
              ('ret', 'mp', 'pagos', 630, 'sucursal'),
              ('msg', 'pagos', 'mp', 648, 'crearCaja(sucursal)'),
              ('ret', 'mp', 'pagos', 664, 'caja'),
              ('ret', 'pagos', 'cobro', 675, 'caja'),
              ('ret', 'cobro', 'pant', 710, 'vinculada'),
              ('ret', 'pant', 'actor', 735, 'cuenta vinculada')],
    notas=[(450, 690, 200, ['Guarda el token cifrado y la caja.'], (425, 700))])

cancelar = diagrama(
    [('actor', 70, ': Comprador o Vendedor', True), ('pant', 240, ':PantallaDeOperación', True),
     ('trans', 430, 'transaccion_router', False), ('cuentas', 620, 'cuentas', False), ('pagos', 830, 'pagos', False),
     ('mp', 1070, ':MercadoPago', True)],
    640, ancho=1180,
    activaciones=[('pant', 90, 615), ('trans', 120, 590), ('trans', 178, 345, 8), ('trans', 395, 495, 8), ('cuentas', 220, 245),
                  ('pagos', 285, 335), ('pagos', 435, 485), ('mp', 305, 325), ('mp', 455, 475)],
    mensajes=[('msg', 'actor', 'pant', 90, 'cancelar()'),
              ('msg', 'pant', 'trans', 120, 'cancelar_transaccion(id)'),
              ('self', 'trans', None, 160, '_anular_qr(operación)'),
              ('msg', 'trans', 'cuentas', 220, '[hay un QR reciente]\nobtener(idVendedor)', 8),
              ('ret', 'cuentas', 'trans', 245, 'token, caja'),
              ('msg', 'trans', 'pagos', 285, '[hay un QR reciente] cancelar_orden(token, idOrden)', 8),
              ('msg', 'pagos', 'mp', 305, 'cancelarOrden(idOrden)'),
              ('ret', 'mp', 'pagos', 325, 'orden'),
              ('self', 'trans', None, 377, '[comisión pagada y contacto sin ver] devolver_comision(id, idPago)'),
              ('msg', 'trans', 'pagos', 435, 'reembolsar(idPago, claveDeIdempotencia)', 8),
              ('msg', 'pagos', 'mp', 455, 'crearDevolución(idPago, clave)'),
              ('ret', 'mp', 'pagos', 475, 'devolución'),
              ('self', 'trans', None, 525, '_cerrar(id, nuevoEstado, idPublicación, disponible)'),
              ('ret', 'trans', 'pant', 590, 'nuevoEstado'),
              ('ret', 'pant', 'actor', 615, 'operación cancelada')],
    notas=[(850, 520, 270, ['Los cambios en la base se confirman juntos.', 'Si Mercado Pago rechaza, no cambia nada.'], (770, 539))])

open(f'{DESTINO}/secuencia-pagar.svg', 'w', encoding='utf-8').write(pago)
open(f'{DESTINO}/secuencia-cancelar.svg', 'w', encoding='utf-8').write(cancelar)
open(f'{DESTINO}/secuencia-cobrar.svg', 'w', encoding='utf-8').write(cobrar)
open(f'{DESTINO}/secuencia-vincular.svg', 'w', encoding='utf-8').write(vincular)
print('ok')
