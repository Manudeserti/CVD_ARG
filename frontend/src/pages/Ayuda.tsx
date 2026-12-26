import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { claseTarjeta, Titulo } from '../ui'

const CABECERAS: Record<string, string> = { Comprar: 'bg-naranja', Vender: 'bg-amarillo', Donar: 'bg-menta' }

function Paso({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section className={`${claseTarjeta} flex flex-col overflow-hidden`}>
      <h2 className={`px-5 py-2.5 font-mano text-[30px] leading-[1.1] ${CABECERAS[titulo]}`}>{titulo}</h2>
      <ol className="list-decimal pt-3 pr-5 pb-5 pl-10">{children}</ol>
    </section>
  )
}

function Pregunta({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <details className={`${claseTarjeta} overflow-hidden`}>
      <summary className="min-h-8 cursor-pointer bg-cielo px-5 py-3 font-semibold">{titulo}</summary>
      <p className="px-5 pt-2 pb-4">{children}</p>
    </details>
  )
}

export default function Ayuda() {
  return (
    <>
      <Titulo>Ayuda</Titulo>
      <div className="flex max-w-2xl flex-col gap-5 leading-normal">
        <Paso titulo="Comprar">
          <li>Reservás el artículo y pagás la comisión con Mercado Pago: el 5 % del precio, aparte del precio.</li>
          <li>Tocás "Ver contacto" y coordinan el encuentro. Tienen 7 días.</li>
          <li>En el encuentro pagás el precio, en efectivo o con el QR del vendedor.</li>
        </Paso>
        <Paso titulo="Vender">
          <li>Publicás el artículo con su colegio, fotos y precio.</li>
          <li>Cuando alguien lo reserva y pide ver el contacto, los dos ven los datos del otro.</li>
          <li>En el encuentro cobrás con tu QR de Mercado Pago, o en efectivo escaneando el código de entrega del comprador.</li>
        </Paso>
        <Paso titulo="Donar">
          <li>Publicás el artículo como donación: no tiene precio ni comisión.</li>
          <li>Quien lo reserva ve tu contacto enseguida. Tienen 4 días para el retiro.</li>
          <li>Al entregarlo, escaneás el código de entrega de quien lo recibe.</li>
        </Paso>

        <h2 className="font-mano text-[30px] leading-[1.1]">Preguntas frecuentes</h2>
        <div className="flex flex-col gap-2.5">
          <Pregunta titulo="¿Me devuelven la comisión si me arrepiento?">
            Sí, completa, si todavía no viste el contacto: desde la operación o con el <Link to="/arrepentimiento" className="underline">botón de arrepentimiento</Link>. Después de ver el contacto ya no se devuelve, salvo que falle el vendedor.
          </Pregunta>
          <Pregunta titulo="¿Y si el vendedor no aparece o el artículo no es lo publicado?">
            Desde la operación podés reclamar la comisión mientras está en curso o hasta 48 horas después de que vence.
          </Pregunta>
          <Pregunta titulo="¿Y si no llegamos a encontrarnos en 7 días?">
            Cualquiera de los dos puede tocar "Pedir 7 días más" en la operación, una sola vez.
          </Pregunta>
          <Pregunta titulo="Mi colegio no aparece">
            Al publicar, tocá "¿No está tu colegio? Dalo de alta". El artículo aparece en el catálogo cuando se acepta el colegio.
          </Pregunta>
        </div>

        <p>¿Otra consulta? Escribinos a <a href="mailto:CVD.ARG@gmail.com" className="underline">CVD.ARG@gmail.com</a>.</p>
      </div>
    </>
  )
}
