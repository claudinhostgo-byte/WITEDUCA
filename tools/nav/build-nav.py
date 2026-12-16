# -*- coding: utf-8 -*-
"""Inyecta la navegacion y el pie de pagina canonicos en todas las paginas.

La nav estaba duplicada a mano en 10 archivos: cada cambio eran 10 ediciones y
se desincronizaban. Aqui vive la definicion unica; el script reemplaza el bloque
<header class="nav"> ... </header> y <footer class="footer"> ... </footer> de
cada pagina, y marca aria-current segun la URL de esa pagina.

Uso:  python tools/nav/build-nav.py            (escribe)
      python tools/nav/build-nav.py --check    (solo avisa si algo esta desfasado)

El sitio sigue siendo HTML estatico sin build: este script se corre a mano
cuando cambia el menu, y su salida se commitea.
"""
import io
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# --- Definicion unica del menu -------------------------------------------------
# Agrupado por tipo de servicio: es como decide quien compra. El eje
# Microsoft / Anthropic vive dentro de "Cursos" y en el selector de la home.
# Ningun item cambia de URL respecto de la version anterior del sitio.
# (etiqueta, ref, descriptor de audiencia, items). items=None -> enlace directo.
#
# Se descarto renombrar el item a "Programas empresariales": sube el minimo de
# viewport de 891 a 986 px (obligaria a subir el hamburguesa de 900 a 1000) y,
# peor, al etiquetar solo un grupo como empresarial el lector deduce que los
# otros dos no lo son, cuando Formacion in-company, Asesorias y Agentes tambien
# van a empresa. El descriptor lo dice sin esa asimetria y sin costo de ancho.
NAV = [
    ('Inicio', '/', None, None),
    ('Programas', 'nav-programas', 'Para tu organización', [
        ('Adopción Garantizada', '/adopcion-garantizada/'),
        ('Nivelación tecnológica', '/oferta/#nivelacion'),
    ]),
    ('Cursos', 'nav-cursos', 'Empresa y personas', [
        ('Formación in-company', '/oferta/#cursos'),
        ('Cursos abiertos', '/cursos-abiertos/'),
        ('Claude y certificaciones', '/claude/'),
        ('Recursos oficiales', '/recursos/'),
    ]),
    # /consultores/ esta oculto a proposito: ni relatores ni tarifas estan
    # definidos. Al publicarlo, devolver aqui ('Horas con un consultor',
    # '/consultores/') y quitar el noindex de la pagina. Ver el README.
    ('Consultoría', 'nav-consultoria', 'Asesoría y automatización', [
        ('Selección de plataforma', '/seleccion-de-plataforma/'),
        ('Asesorías en IA y gobernanza', '/oferta/#asesorias'),
        ('Agentes autónomos', '/oferta/#agentes'),
    ]),
    # Un desplegable de un solo item es ruido: Nosotros queda como enlace directo.
    ('Nosotros', '/nosotros/', None, None),
]
CTA = ('Conversemos', '/contacto/')

FOOTER_COLS = [
    ('Programas', [
        ('Adopción Garantizada', '/adopcion-garantizada/'),
        ('Nivelación tecnológica', '/oferta/#nivelacion'),
    ]),
    ('Cursos', [
        ('Formación in-company', '/oferta/#cursos'),
        ('Cursos abiertos', '/cursos-abiertos/'),
        ('Claude y certificaciones', '/claude/'),
        ('Recursos oficiales', '/recursos/'),
    ]),
    ('Consultoría', [
        ('Selección de plataforma', '/seleccion-de-plataforma/'),
        ('Asesorías en IA', '/oferta/#asesorias'),
        ('Agentes autónomos', '/oferta/#agentes'),
    ]),
    ('WITEDUCA', [
        ('Toda la oferta', '/oferta/'),
        ('Quiénes somos', '/nosotros/'),
        ('Contacto', '/contacto/'),
        ('informacion@witeduca.cl', 'mailto:informacion@witeduca.cl'),
        ('Aviso de privacidad', '/privacidad/'),
    ]),
]

# --- Catalogo de intereses: fuente unica -------------------------------------
# De aqui salen los tres lugares que deben coincidir o la API rechaza el envio:
#   1. el <select name="interes"> del formulario de /contacto/
#   2. el <select name="interes"> del modal, inyectado en todas las paginas
#   3. la lista INTERESES de api/src/lead.js
# Cada valor es tambien el que va en data-form="..." del boton que abre el modal.
INTERESES = [
    ('Programas', [
        'Adopción Garantizada',
        'Nivelación tecnológica',
    ]),
    ('Cursos in-company · Microsoft', [
        'Piso Digital',
        'Copilot en el trabajo diario',
        'Power Platform para el negocio',
        'Dynamics 365 para ventas y servicio',
        'Dynamics 365 para finanzas y operaciones',
        'IA aplicada para líderes',
        'Constructor de agentes',
    ]),
    ('Cursos abiertos', [
        'Curso abierto: Copilot en el trabajo diario',
        'Curso abierto: IA aplicada para líderes',
    ]),
    ('Claude de Anthropic', [
        'Claude en el trabajo diario',
        'Claude Duet',
        'Certificación Claude Associate',
        'Certificación Claude Developer',
        'Certificación Claude Architect – Foundations',
        'Certificación Claude Architect – Professional',
    ]),
    ('Asesorías en IA', [
        'Selección de Plataforma',
        'Diagnóstico de Madurez IA',
        'Política y Gobernanza de IA',
        'Acompañamiento en IA',
    ]),
    ('Otro', [
        # Para los CTA genericos de pagina ("Conversemos", "Cual Copilot
        # necesito?"): la persona no eligio un curso, quiere que la orienten.
        'Todavía no lo sé, quiero orientación',
        'Agendar hora con un consultor',
        'Otro',
    ]),
]

# Valores de la version anterior del sitio. Ya no se ofrecen en los select, pero
# la API los sigue aceptando para que un enlace viejo que ande circulando por
# correo no falle al enviar.
INTERESES_LEGADO = [
    'Formación in-company',
    'Asesoría en IA / Gobernanza',
    'Curso abierto',
    'Formación en Claude',
]


def valores_intereses():
    out = []
    for _, items in INTERESES:
        out.extend(items)
    return out


def opciones_select():
    """<optgroup> con las opciones, para pegar dentro de un <select>."""
    fuera = []
    for grupo, items in INTERESES:
        if grupo == 'Otro':
            fuera.extend(items)
            continue
        ops = u''.join(u'<option>%s</option>' % i for i in items)
        fuera.append(u'<optgroup label="%s">%s</optgroup>' % (grupo, ops))
    return u''.join(
        o if o.startswith('<optgroup') else u'<option>%s</option>' % o
        for o in fuera
    )


# Site key publica de Cloudflare Turnstile. Va en el HTML a proposito: es
# publica por diseno, lo secreto es TURNSTILE_SECRET y vive en Azure.
# Vacia = no se inyecta el widget ni el script, y el formulario funciona sin
# verificacion. Asi se puede desplegar el codigo antes de tener las llaves.
TURNSTILE_SITEKEY = '0x4AAAAAAErb2u1CQC3VqGpb'


def widget_turnstile():
    if not TURNSTILE_SITEKEY:
        return u''
    return (u'        <div class="cf-turnstile" data-sitekey="%s" data-theme="light"'
            u' data-language="es"></div>\n' % TURNSTILE_SITEKEY)


def script_turnstile():
    if not TURNSTILE_SITEKEY:
        return u''
    return (u'<script src="https://challenges.cloudflare.com/turnstile/v0/api.js"'
            u' async defer></script>\n')


# Token publico de Cloudflare Web Analytics. Va en el HTML a proposito: el
# beacon es anonimo, sin cookies ni datos personales, asi que no hay secreto.
# Vacio = no se inyecta nada. Se activa pegando el token y regenerando.
CF_ANALYTICS_TOKEN = 'b24b1c791e414ace9d886295ede0bd0d'


def script_analytics():
    if not CF_ANALYTICS_TOKEN:
        return u''
    return (u'<script defer src="https://static.cloudflareinsights.com/beacon.min.js"'
            u' data-cf-beacon=\'{"token": "%s"}\'></script>\n' % CF_ANALYTICS_TOKEN)


# --- Etiqueta de Google (gtag.js) ---------------------------------------------
# ID de la cuenta de Google Ads 807-842-4837 (W-IT). Es publico por definicion,
# igual que el token del beacon de Cloudflare. Vacio = no se inyecta nada en
# ninguna pagina: ese es el interruptor para apagar el seguimiento sin tener que
# tocar las 12 paginas a mano.
#
# OJO antes de que esto llegue a main: /privacidad/ afirma hoy que el sitio "no
# usa cookies de publicidad ni de seguimiento". Con esta etiqueta esa frase deja
# de ser cierta. Hay que reescribir el aviso y resolver el banner de
# consentimiento (Ley 21.719) primero. Ver el README.
#
# La etiqueta del evento de conversion vive en assets/site.js, que es donde se
# dispara: cuando la API confirma el envio del formulario.
GOOGLE_TAG_ID = 'AW-634509758'


def script_gtag():
    if not GOOGLE_TAG_ID:
        return u''
    return (u'<!-- Google tag (gtag.js) -->\n'
            u'<script async src="https://www.googletagmanager.com/gtag/js?id=%(id)s"></script>\n'
            u'<script>\n'
            u'  window.dataLayer = window.dataLayer || [];\n'
            u'  function gtag(){dataLayer.push(arguments);}\n'
            u"  gtag('js', new Date());\n"
            u"  gtag('config', '%(id)s');\n"
            u'</script>\n') % {'id': GOOGLE_TAG_ID}


CAMPOS_FORM = u"""        <div class="form__row">
          <label class="field">Nombre
            <input type="text" name="nombre" placeholder="Tu nombre" autocomplete="name" required maxlength="120">
          </label>
          <label class="field">Empresa u organización
            <input type="text" name="empresa" placeholder="Tu organización" autocomplete="organization" maxlength="100">
          </label>
        </div>
        <div class="form__row">
          <label class="field">Cargo <small>(opcional)</small>
            <input type="text" name="cargo" placeholder="Gerente de TI, jefa de personas…" autocomplete="organization-title" maxlength="100">
          </label>
          <label class="field">Tamaño de la organización
            <select name="tamano" required>
              <option value="" selected disabled>Selecciona</option>
              <option>Solo yo</option>
              <option>2 a 50 personas</option>
              <option>51 a 500 personas</option>
              <option>Más de 500 personas</option>
              <option>Sector público</option>
            </select>
          </label>
        </div>
        <div class="form__row">
          <label class="field">Correo
            <input type="email" name="correo" placeholder="nombre@empresa.cl" autocomplete="email" required maxlength="100">
          </label>
          <label class="field">Teléfono <small>(opcional)</small>
            <input type="tel" name="telefono" placeholder="+56 9 …" autocomplete="tel" maxlength="50">
          </label>
        </div>
        <label class="field">¿Qué te interesa?
          <select name="interes" required>%(opciones)s</select>
        </label>
        <label class="field">Mensaje <small>(opcional)</small>
          <textarea name="mensaje" rows="3" placeholder="Cuéntanos brevemente tu situación" maxlength="2000"></textarea>
        </label>
        <input class="hp" type="text" name="sitio" tabindex="-1" autocomplete="off" aria-hidden="true">
%(turnstile)s        <div class="form__error" role="alert" hidden></div>
        <button class="form__submit" type="submit">Enviar</button>
        <p class="form__note">O escríbenos directo a <a href="mailto:informacion@witeduca.cl">informacion@witeduca.cl</a></p>
"""


def construir_modal():
    """El segundo de los dos formularios del sitio, inyectado en cada pagina.

    Se abre al pinchar cualquier boton con data-form="<interes>" y precarga ese
    interes en el select. Los botones conservan su href a /contacto/?interes=...,
    asi que sin JavaScript siguen funcionando como enlace normal.
    """
    return (
        u'<!-- modal:inicio -->\n'
        u'<div class="modal" id="modal-form" hidden>\n'
        u'  <div class="modal__fondo" data-modal-cerrar></div>\n'
        u'  <div class="modal__caja" role="dialog" aria-modal="true" aria-labelledby="modal-titulo">\n'
        u'    <button class="modal__x" type="button" data-modal-cerrar aria-label="Cerrar">&times;</button>\n'
        u'    <div class="modal__cab">\n'
        u'      <p class="eyebrow eyebrow--green" data-modal-sobre></p>\n'
        u'      <h2 class="modal__t" id="modal-titulo">Cuéntanos qué necesitas</h2>\n'
        u'      <p class="modal__sub">Te respondemos al correo que dejes. Sin compromiso.</p>\n'
        u'    </div>\n'
        u'    <form class="form" id="form-modal" method="post" action="/api/contacto" novalidate>\n'
        + CAMPOS_FORM % {'opciones': opciones_select(), 'turnstile': widget_turnstile()} +
        u'    </form>\n'
        u'    <div class="form__ok" hidden>\n'
        u'      <div class="check">&#10003;</div>\n'
        u'      <h2>Listo, recibimos tu mensaje</h2>\n'
        u'      <p>Te escribimos al correo que dejaste. Si es urgente, tambi\u00e9n puedes'
        u' escribirnos a <a href="mailto:informacion@witeduca.cl">informacion@witeduca.cl</a>.</p>\n'
        u'      <button class="btn btn--navy btn--sm" type="button" data-modal-cerrar>Cerrar</button>\n'
        u'    </div>\n'
        u'  </div>\n'
        u'</div>\n'
        + script_turnstile()
        + script_analytics()
        + u'<!-- modal:fin -->'
    )


LEGAL = (u'© 2026 W-IT SpA · Apoquindo 3039, Las Condes, Santiago de Chile · '
         u'Claude y Anthropic son marcas de Anthropic PBC. WITEDUCA no está afiliada '
         u'a Anthropic; las certificaciones las emite Anthropic.')

LEGAL_404 = (u'© 2026 W-IT SpA · Apoquindo 3039, Las Condes, Santiago de Chile · '
             u'<a href="mailto:informacion@witeduca.cl" style="color: rgba(255,255,255,0.75)">'
             u'informacion@witeduca.cl</a>')

# archivo -> URL publica. None = sin URL propia (404), no marca nada como actual.
PAGINAS = {
    'index.html': '/',
    'oferta/index.html': '/oferta/',
    'adopcion-garantizada/index.html': '/adopcion-garantizada/',
    'cursos-abiertos/index.html': '/cursos-abiertos/',
    'claude/index.html': '/claude/',
    'consultores/index.html': '/consultores/',
    'nosotros/index.html': '/nosotros/',
    'recursos/index.html': '/recursos/',
    'seleccion-de-plataforma/index.html': '/seleccion-de-plataforma/',
    'gobernanza-de-ia/index.html': '/gobernanza-de-ia/',
    'contacto/index.html': '/contacto/',
    'privacidad/index.html': '/privacidad/',
    '404.html': None,
}


def es_actual(href, url):
    """Un item es la pagina actual solo si coincide exacto y sin ancla.

    Por eso /oferta/ no marca nada: al menu entra por cuatro anclas distintas
    (#cursos, #nivelacion, #asesorias, #agentes) y marcar una sola seria mentir
    sobre por donde llego la persona.
    """
    return url is not None and href == url


def construir_nav(url):
    filas = []
    for etiqueta, ref, descriptor, items in NAV:
        if items is None:
            act = ' aria-current="page"' if es_actual(ref, url) else ''
            filas.append(u'    <li><a href="%s"%s>%s</a></li>' % (ref, act, etiqueta))
            continue
        hay_actual = any(es_actual(h, url) for _, h in items)
        clase = ' nav__group--current' if hay_actual else ''
        enlaces = u''.join(
            u'<li><a href="%s"%s>%s</a></li>' % (
                h, ' aria-current="page"' if es_actual(h, url) else '', t)
            for t, h in items
        )
        filas.append(
            u'    <li class="nav__group%s">\n'
            u'      <button class="nav__btn" type="button" aria-expanded="false" aria-controls="%s">%s</button>\n'
            u'      <div class="nav__panel" id="%s" hidden><p class="nav__panel-t">%s</p><ul>%s</ul></div>\n'
            u'    </li>' % (clase, ref, etiqueta, ref, descriptor, enlaces)
        )
    # Presencia en Chile y Peru: dos banderitas discretas antes del CTA. Van
    # dentro del <ul>, asi que en movil viajan al menu desplegable.
    filas.append(
        u'    <li class="nav__flags" title="Presencia en Chile y Perú" aria-label="Presencia en Chile y Perú">\n'
        u'      <img src="/assets/banderas/chile.svg" alt="" width="16" height="11">\n'
        u'      <img src="/assets/banderas/peru.svg" alt="" width="16" height="11">\n'
        u'    </li>'
    )
    cta_act = ' aria-current="page"' if es_actual(CTA[1], url) else ''
    filas.append(u'    <li><a class="nav__cta" href="%s"%s>%s</a></li>' % (CTA[1], cta_act, CTA[0]))

    return (
        u'<header class="nav">\n'
        u'  <a class="nav__brand" href="/">\n'
        u'    <img class="nav__logo" src="/assets/logo-color-mark.png" alt="W-IT" width="746" height="557">\n'
        u'    <span class="nav__tag">Adopción y<br>Formación</span>\n'
        u'    <img class="nav__partner" src="/assets/ms-solutions-partner.png" alt="Microsoft Solutions Partner" width="925" height="420">\n'
        u'  </a>\n'
        u'  <button class="nav__toggle" type="button" aria-expanded="false" aria-controls="menu" aria-label="Abrir menú"><span></span><span></span><span></span></button>\n'
        u'  <ul class="nav__links" id="menu">\n'
        + u'\n'.join(filas) + u'\n'
        u'  </ul>\n'
        u'</header>'
    )


def construir_footer(url, minimo=False):
    if minimo:
        return (
            u'<footer class="footer">\n'
            u'  <div class="wrap">\n'
            u'    <div class="footer__legal" style="margin-top: 0; padding-top: 0; border-top: 0">%s</div>\n'
            u'  </div>\n'
            u'</footer>' % LEGAL_404
        )
    cols = []
    for titulo, items in FOOTER_COLS:
        lis = u''.join(
            u'<li><a href="%s"%s>%s</a></li>' % (
                h, ' aria-current="page"' if es_actual(h, url) else '', t)
            for t, h in items
        )
        cols.append(u'        <div><p class="footer__col-t">%s</p><ul>%s</ul></div>' % (titulo, lis))
    return (
        u'<footer class="footer">\n'
        u'  <div class="wrap">\n'
        u'    <div class="footer__row">\n'
        u'      <div>\n'
        u'        <img class="footer__logo" src="/assets/logo-white-mark.png" alt="W-IT" width="746" height="557">\n'
        u'        <p class="footer__tag">Adopción y Formación</p>\n'
        u'        <p class="footer__claim">We Make It Simple</p>\n'
        u'      </div>\n'
        u'      <nav class="footer__links" aria-label="Enlaces del pie de página">\n'
        + u'\n'.join(cols) + u'\n'
        u'      </nav>\n'
        u'    </div>\n'
        u'    <div class="footer__legal">%s</div>\n'
        u'  </div>\n'
        u'</footer>' % LEGAL
    )


RE_NAV = re.compile(r'<header class="nav">.*?</header>', re.S)
RE_FOOTER = re.compile(r'<footer class="footer">.*?</footer>', re.S)
RE_MODAL = re.compile(r'<!-- modal:inicio -->.*?<!-- modal:fin -->', re.S)
RE_SELECT = re.compile(r'(<select name="interes" required>)(.*?)(</select>)', re.S)


def poner_modal(s):
    """Inserta o reemplaza el modal justo antes de </body>."""
    modal = construir_modal()
    if RE_MODAL.search(s):
        return RE_MODAL.sub(lambda m: modal, s, count=1)
    return s.replace('</body>', modal + '\n\n</body>', 1)


AVISO_DATOS = (u'<p class="form__legal">Al enviar, tratamos tus datos seg\u00fan nuestro '
               u'<a href="/privacidad/">Aviso de privacidad</a>.</p>')

RE_NOTA = re.compile(
    r'(<p class="form__note">.*?</p>\n)(\s*)(?:<p class="form__legal">.*?</p>\n\s*)?',
    re.S)


def poner_aviso(s):
    """Deja el aviso de privacidad justo despues de la nota de cada formulario.

    Idempotente: si ya estaba, lo reemplaza. Aplica a los dos formularios del
    sitio, el del modal y el de /contacto/, sin tocarlos a mano.
    """
    def sub(m):
        return m.group(1) + m.group(2) + AVISO_DATOS + '\n' + m.group(2)
    return RE_NOTA.sub(sub, s)


RE_HP = re.compile(
    r'(<input class="hp"[^>]*>\n)(\s*)(?:<div class="cf-turnstile"[^>]*></div>\n\s*)?'
    r'(<div class="form__error")')


def poner_turnstile(s):
    """Deja el widget justo antes de la caja de error de cada formulario.

    Idempotente: si ya estaba, lo reemplaza; si TURNSTILE_SITEKEY esta vacia, lo
    quita. Aplica a los dos formularios del sitio sin tocarlos a mano.
    """
    w = widget_turnstile()
    if w:
        w = w.strip() + '\n'

    def sub(m):
        sangria = m.group(2)
        return m.group(1) + (sangria + w if w else '') + sangria + m.group(3)

    return RE_HP.sub(sub, s)


RE_GTAG = re.compile(
    r'(<meta name="viewport"[^>]*>\n)'
    r'(?:<!-- Google tag \(gtag\.js\) -->\n'
    r'<script async[^>]*></script>\n'
    r'<script>.*?</script>\n)?',
    re.S)


def poner_gtag(s):
    """Deja la etiqueta de Google lo mas arriba posible del <head>.

    Google pide que vaya antes que cualquier otro script: si carga despues, se
    pierden los eventos disparados mientras tanto. Idempotente: si ya estaba la
    reemplaza, y con GOOGLE_TAG_ID vacio la borra de las 12 paginas.
    """
    return RE_GTAG.sub(lambda m: m.group(1) + script_gtag(), s, count=1)


def poner_opciones(s):
    """Sincroniza las opciones de cualquier <select name="interes"> de la pagina."""
    ops = opciones_select()
    return RE_SELECT.sub(lambda m: m.group(1) + ops + m.group(3), s)


def escribir_lead_js():
    """Reescribe la lista INTERESES de api/src/lead.js entre sus marcadores."""
    ruta = os.path.join(RAIZ, 'api', 'src', 'lead.js')
    s = io.open(ruta, encoding='utf-8').read()
    valores = valores_intereses()
    lineas = [u'const INTERESES = [']
    for v in valores:
        lineas.append(u"  '%s'," % v)
    lineas.append(u'  // Valores de la version anterior: no se ofrecen en los select, pero se')
    lineas.append(u'  // siguen aceptando para no romper enlaces viejos que anden circulando.')
    for v in INTERESES_LEGADO:
        lineas.append(u"  '%s'," % v)
    lineas.append(u'];')
    bloque = u'\n'.join(lineas)
    nuevo = re.sub(
        r'(/\* build-nav:intereses-inicio \*/\n).*?(\n/\* build-nav:intereses-fin \*/)',
        lambda m: m.group(1) + bloque + m.group(2), s, count=1, flags=re.S)
    if nuevo == s:
        return False
    io.open(ruta, 'w', encoding='utf-8', newline='').write(nuevo)
    return True


def main():
    solo_check = '--check' in sys.argv
    desfasadas, tocadas = [], []
    for archivo, url in sorted(PAGINAS.items()):
        ruta = os.path.join(RAIZ, archivo)
        s = original = io.open(ruta, encoding='utf-8').read()

        if len(RE_NAV.findall(s)) != 1:
            raise SystemExit('ERROR: %s no tiene exactamente un <header class="nav">' % archivo)
        if len(RE_FOOTER.findall(s)) != 1:
            raise SystemExit('ERROR: %s no tiene exactamente un <footer class="footer">' % archivo)

        s = RE_NAV.sub(lambda m: construir_nav(url), s, count=1)
        s = RE_FOOTER.sub(lambda m: construir_footer(url, minimo=(archivo == '404.html')), s, count=1)
        s = poner_gtag(s)
        s = poner_modal(s)
        s = poner_opciones(s)
        s = poner_turnstile(s)
        s = poner_aviso(s)

        if s == original:
            continue
        desfasadas.append(archivo)
        if not solo_check:
            io.open(ruta, 'w', encoding='utf-8', newline='').write(s)
            tocadas.append(archivo)

    lead_cambio = False
    if not solo_check:
        lead_cambio = escribir_lead_js()

    if solo_check:
        if desfasadas:
            print('DESFASADAS (%d):' % len(desfasadas))
            for f in desfasadas:
                print('  ' + f)
            raise SystemExit(1)
        print('OK: las %d paginas tienen la nav y el footer al dia.' % len(PAGINAS))
    else:
        if lead_cambio:
            print('api/src/lead.js: lista INTERESES regenerada (%d valores + %d legado)'
                  % (len(valores_intereses()), len(INTERESES_LEGADO)))
        print('Actualizadas %d de %d paginas:' % (len(tocadas), len(PAGINAS)))
        for f in tocadas:
            print('  ' + f)
        if not tocadas:
            print('  (ninguna: ya estaban al dia)')


if __name__ == '__main__':
    main()
