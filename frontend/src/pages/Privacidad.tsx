import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Titulo } from '../ui'

// Correo para ejercer los derechos de la Ley 25.326 que no se resuelven desde "Mi cuenta"
const CORREO_CONTACTO = 'CVD.ARG@gmail.com'

function Parte({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="font-mano text-[30px] leading-[1.1]">{titulo}</h2>
      {children}
    </section>
  )
}

/** Política de privacidad (Ley 25.326, art. 6: qué se informa al pedir los datos). */
export default function Privacidad() {
  return (
    <>
      <Titulo>Política de privacidad</Titulo>
      <div className="flex max-w-2xl flex-col gap-5 leading-normal">
        <p>CVD es una plataforma para comprar, vender y donar uniformes y útiles escolares usados. Esta política explica qué datos personales guarda, para qué los usa, con quién los comparte y cómo podés acceder a ellos, corregirlos o borrarlos.</p>

        <Parte titulo="Qué datos guardamos">
          <ul className="list-disc pl-5">
            <li>Al crear la cuenta: nombre, apellido, correo y, si lo cargás, teléfono. La contraseña se guarda cifrada, de forma que nadie puede leerla.</li>
            <li>Al publicar: los datos y las fotos de cada artículo, y el colegio al que corresponde.</li>
            <li>Al operar: las reservas, los pagos de la comisión, las entregas y los reclamos, con sus fechas y las fotos que adjuntes.</li>
            <li>Si vinculás tu cuenta de Mercado Pago para cobrar con QR: las credenciales que entrega Mercado Pago, cifradas. CVD nunca ve tu contraseña de Mercado Pago.</li>
          </ul>
          <p>Nombre, apellido, correo y contraseña son necesarios para tener una cuenta; sin ellos no se puede publicar ni reservar. El teléfono es opcional.</p>
        </Parte>

        <Parte titulo="Para qué los usamos">
          <p>Solo para que funcione la plataforma: identificar tu cuenta, mostrar tus publicaciones, poner en contacto a las partes de cada operación, cobrar y devolver la comisión, resolver reclamos y mostrar la reputación de cada vendedor según sus ventas concretadas y fallidas. No los usamos para publicidad ni los vendemos.</p>
        </Parte>

        <Parte titulo="Con quién los compartimos">
          <ul className="list-disc pl-5">
            <li><strong>La otra parte de una operación</strong> ve tu nombre, apellido, correo y teléfono: en una venta, cuando el comprador pagó la comisión y tocó «Ver contacto»; en una donación, cuando se pide el artículo.</li>
            <li><strong>Mercado Pago</strong> procesa el pago de la comisión, su devolución y el cobro con QR.</li>
            <li><strong>Supabase y Vercel</strong> alojan la base de datos, las fotos y la aplicación. Sus servidores están fuera de la Argentina.</li>
          </ul>
        </Parte>

        <Parte titulo="Cuánto tiempo los guardamos">
          <p>Mientras tengas la cuenta. Si la borrás, se eliminan tu nombre, tu correo y tu teléfono, y tus artículos salen del catálogo. Las operaciones cerradas se conservan sin tus datos, como registro de los pagos y de los reclamos.</p>
        </Parte>

        <Parte titulo="Tus derechos">
          <p>Desde <Link to="/cuenta" className="underline">Mi cuenta</Link> podés ver y corregir tus datos y borrar la cuenta. Para cualquier otro pedido sobre tus datos, escribinos a <a href={`mailto:${CORREO_CONTACTO}`} className="underline">{CORREO_CONTACTO}</a>.</p>
          <p className="text-sm">El titular de los datos personales tiene la facultad de ejercer el derecho de acceso a los mismos en forma gratuita a intervalos no inferiores a seis meses, salvo que se acredite un interés legítimo al efecto conforme lo establecido en el artículo 14, inciso 3 de la Ley Nº 25.326.</p>
          <p className="text-sm">La Agencia de Acceso a la Información Pública, en su carácter de órgano de control de la Ley Nº 25.326, tiene la atribución de atender las denuncias y reclamos que interpongan quienes resulten afectados en sus derechos por incumplimiento de las normas vigentes en materia de protección de datos personales.</p>
        </Parte>

        <Parte titulo="Cookies">
          <p>La plataforma usa una sola cookie, para mantener la sesión iniciada. El navegador guarda además, en tu dispositivo, tu nombre para mostrarlo y la ubicación que elegiste para el catálogo. No hay cookies de publicidad ni de seguimiento.</p>
        </Parte>
      </div>
    </>
  )
}
