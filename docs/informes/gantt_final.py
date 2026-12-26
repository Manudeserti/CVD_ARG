"""Genera gantt-final.svg (figura 1 del informe final): previsto en el protocolo y ejecutado según docs/horas.csv, por semanas."""
import csv
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).parent
MESES = ["Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
D = lambda dia, mes: date(2026, mes, dia)  # noqa: E731
HITOS = [  # nombre, color, previsto en el protocolo
    ("1. Relevamiento y requerimientos", "#d64545", D(21, 9), D(30, 9)),
    ("2. Arquitectura, datos e interfaz", "#3d7be0", D(1, 10), D(14, 10)),
    ("3. Backend y API", "#8e6cc9", D(15, 10), D(2, 11)),
    ("4. Módulo transaccional", "#c2559d", D(3, 11), D(14, 11)),
    ("5. Validación con QR", "#1f9e92", D(15, 11), D(24, 11)),
    ("6. Frontend responsive", "#e8822e", D(25, 11), D(11, 12)),
    ("7. Pruebas y despliegue", "#c9a20c", D(12, 12), D(21, 12)),
    ("8. Memoria y manuales", "#4f9a3e", D(22, 12), D(26, 12)),
]
# Filas del registro que resumen un período y no un día: (fecha, hito) -> comienzo
PERIODOS = {("2026-09-14", "1"): D(28, 5)} | {("2026-12-26", h): D(21, 12) for h in "3456"}
X0, C, H, F, Y = 326, 28, 38, 50, 4


def semanas(desde, hasta):
    dias = (desde + timedelta(i) for i in range((hasta - desde).days + 1))
    return {(f.month - 5) * 4 + min((f.day - 1) // 7, 3) for f in dias}


def tramos(celdas):
    salida = []
    for k in sorted(celdas):
        if salida and k == salida[-1][1] + 1:
            salida[-1][1] = k
        else:
            salida.append([k, k])
    return salida


ejecutado = [set() for _ in HITOS]
for fila in csv.DictReader(open(AQUI.parent / "horas.csv", encoding="utf8")):
    hito, fin = fila["actividad"][0], date.fromisoformat(fila["fecha"])
    ejecutado[int(hito) - 1] |= semanas(PERIODOS.get((fila["fecha"], hito), fin), fin)
ejecutado[7] |= semanas(D(21, 12), D(26, 12))  # revisión final del informe

s, ancho, fin = [], X0 + C * 32 + 10, Y + 2 * H + F * 8


def texto(x, y, t, tam=19, **k):
    s.append(f'<text x="{x}" y="{y}" font-size="{tam}" ' + " ".join(f'{a.replace("_", "-")}="{v}"' for a, v in k.items()) + f">{t}</text>")


for i, (nombre, color, desde, hasta) in enumerate(HITOS):
    y = Y + 2 * H + F * i
    texto(10, y + 32, nombre, font_weight=700)
    for celdas, dy, alto, opacidad in ((semanas(desde, hasta), 7, 12, .4), (ejecutado[i], 24, 20, 1)):
        for a, b in tramos(celdas):
            s.append(f'<rect x="{X0 + a * C}" y="{y + dy}" width="{(b - a + 1) * C}" height="{alto}" rx="3" fill="{color}" fill-opacity="{opacidad}"/>')
texto(10, Y + H + 26, "Semanas", font_weight=700)
for m, mes in enumerate(MESES):
    texto(X0 + (m * 4 + 2) * C, Y + 26, mes, 18, font_weight=700, text_anchor="middle")
    for w in range(4):
        texto(X0 + (m * 4 + w + .5) * C, Y + H + 26, w + 1, 18, text_anchor="middle")
for i, y in enumerate([Y, Y + H] + [Y + 2 * H + F * k for k in range(9)]):
    s.append(f'<path d="M4 {y}H{X0 + 32 * C}" stroke="#17233b" stroke-width="{2.5 if i in (0, 2, 10) else 1}"/>')
for k in range(33):
    mes = k % 4 == 0
    s.append(f'<path d="M{X0 + k * C} {Y + (0 if mes else H)}V{fin}" stroke="#17233b" stroke-opacity="{1 if mes else .3}" stroke-width="{2.5 if mes else 1}"/>')
s.append(f'<path d="M4 {Y}V{fin}" stroke="#17233b" stroke-width="2.5"/>')
for x, alto, opacidad, t in ((10, 13, .4, "Barra fina y clara: previsto en el protocolo (desde el 21/09/2026)"), (680, 21, 1, "Barra gruesa: ejecutado")):
    s.append(f'<rect x="{x}" y="{fin + 28 - alto / 2}" width="40" height="{alto}" rx="3" fill="#17233b" fill-opacity="{opacidad}"/>')
    texto(x + 52, fin + 35, t, 18)
alto = fin + 54
(AQUI / "gantt-final.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" font-family="Arial, Helvetica, sans-serif" fill="#17233b">'
    '<rect width="100%" height="100%" fill="#fff"/>' + "\n".join(s) + "</svg>\n", encoding="utf8")
print(ancho, alto)
