/* WITEDUCA — interacciones del sitio, sin framework.
   Todo el contenido está en el HTML; este archivo solo agrega comportamiento. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* ---- Menú móvil ---- */
  var nav = $(".nav");
  var toggle = $(".nav__toggle");
  if (nav && toggle) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
      if (!open) {
        $$(".nav__group .nav__btn").forEach(function (b) { b.setAttribute("aria-expanded", "false"); });
        $$(".nav__group .nav__panel").forEach(function (pa) { pa.hidden = true; });
      }
    });
    document.addEventListener("keydown", function (e) {
      // Con un desplegable abierto, Escape cierra solo ese: lo hace el bloque de
      // más abajo, que corre después de este listener.
      if (e.key === "Escape" && nav.classList.contains("is-open") && !$(".nav__btn[aria-expanded='true']")) toggle.click();
    });
  }

  /* ---- Menús desplegables de la nav ---- */
  /* Se abren con clic, no con hover: el hover deja los menús inalcanzables en
     táctil y obliga al doble toque. Con clic funciona igual en mouse, teclado
     y dedo. */
  var grupos = $$(".nav__group");
  var btnAbierto = function () { return $(".nav__btn[aria-expanded='true']"); };
  if (grupos.length) {
    var cerrarGrupos = function (excepto) {
      grupos.forEach(function (g) {
        if (g === excepto) return;
        var b = $(".nav__btn", g), pa = $(".nav__panel", g);
        if (b) b.setAttribute("aria-expanded", "false");
        if (pa) pa.hidden = true;
      });
    };
    grupos.forEach(function (g) {
      var b = $(".nav__btn", g), pa = $(".nav__panel", g);
      if (!b || !pa) return;
      b.addEventListener("click", function () {
        var abierto = b.getAttribute("aria-expanded") === "true";
        cerrarGrupos(g);
        b.setAttribute("aria-expanded", String(!abierto));
        pa.hidden = abierto;
      });
    });
    document.addEventListener("click", function (e) {
      if (e.target.closest && !e.target.closest(".nav__group")) cerrarGrupos(null);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      var b = btnAbierto();
      if (b) { cerrarGrupos(null); b.focus(); }
    });
  }

  /* ---- Aparición al hacer scroll ---- */
  var reveals = $$(".reveal");
  if (reveals.length && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
      });
    }, { threshold: 0.12 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("is-in"); });
  }

  /* ---- Contador del mock de la home ---- */
  var counter = $("[data-count]");
  if (counter && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    var target = Number(counter.getAttribute("data-count")) || 0;
    var t0 = null, dur = 1600;
    var tick = function (t) {
      if (t0 === null) t0 = t;
      var p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      counter.textContent = String(Math.round(target * e));
      if (p < 1) requestAnimationFrame(tick);
    };
    counter.textContent = "0";
    requestAnimationFrame(tick);
  }

  /* ---- Roadmap (Adopción Garantizada) ---- */
  var roadmap = $(".roadmap");
  if (roadmap) {
    var steps = $$(".step", roadmap);
    var details = $$(".roadmap__detail", roadmap);
    var progress = $(".roadmap__progress", roadmap);
    var activate = function (i) {
      steps.forEach(function (s, j) {
        s.classList.toggle("is-active", j === i);
        s.classList.toggle("is-done", j < i);
        s.setAttribute("aria-selected", String(j === i));
        s.setAttribute("tabindex", j === i ? "0" : "-1");
      });
      details.forEach(function (d, j) { d.hidden = j !== i; });
      if (progress) progress.style.width = (i / (steps.length - 1)) * 80 + "%";
    };
    steps.forEach(function (s, i) {
      s.addEventListener("click", function () { activate(i); });
      s.addEventListener("mouseenter", function () { activate(i); });
      s.addEventListener("keydown", function (e) {
        var n = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : null;
        if (n !== null && steps[n]) { activate(n); steps[n].focus(); e.preventDefault(); }
      });
    });
    activate(0);
  }

  /* ---- Carrusel de agentes (Oferta) ---- */
  var track = $(".track");
  if (track) {
    var chips = $$(".chip[data-cat]");
    var agents = $$(".agent", track);
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        var cat = c.getAttribute("data-cat");
        chips.forEach(function (x) { x.setAttribute("aria-pressed", String(x === c)); });
        agents.forEach(function (a) { a.hidden = cat !== "todos" && a.getAttribute("data-cat") !== cat; });
        track.scrollTo({ left: 0, behavior: "smooth" });
      });
    });
    var prev = $("[data-scroll='prev']"), next = $("[data-scroll='next']");
    if (prev) prev.addEventListener("click", function () { track.scrollBy({ left: -360, behavior: "smooth" }); });
    if (next) next.addEventListener("click", function () { track.scrollBy({ left: 360, behavior: "smooth" }); });
  }

  /* ---- Filtro por especialidad en una rejilla (Consultores) ---- */
  $$("[data-filter]").forEach(function (grupo) {
    var caja = $("[data-filter-items]", grupo);
    if (!caja) return;
    var chips = $$(".chip[data-cat]", grupo);
    var items = $$("[data-cat]", caja);
    var cuenta = $(".filter__count", grupo);
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        var cat = c.getAttribute("data-cat");
        chips.forEach(function (x) { x.setAttribute("aria-pressed", String(x === c)); });
        var n = 0;
        items.forEach(function (it) {
          var cats = (it.getAttribute("data-cat") || "").split(/\s+/);
          var ver = cat === "todos" || cats.indexOf(cat) !== -1;
          it.hidden = !ver;
          if (ver) n++;
        });
        if (cuenta) cuenta.textContent = n === 1 ? "1 relator" : n + " relatores";
      });
    });
  });

  var sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- Ciclos con avance automático (Gobernanza de IA) ---------------------
     El reloj es la animación CSS de .ciclo__barra: cuando termina, avanza al
     siguiente. Así la pausa con hover sale del CSS y, con reduced-motion, no
     hay animationend y el ciclo queda manual sin código extra. */
  $$("[data-ciclo]").forEach(function (box) {
    var items = $$("[data-ciclo-item]", box);
    var panels = $$("[data-ciclo-panel]", box);
    if (!items.length) return;
    box.style.setProperty("--ciclo-ms", (Number(box.getAttribute("data-ciclo")) || 5000) + "ms");
    box.style.setProperty("--ciclo-n", items.length);
    var actual = 0;
    var activar = function (n) {
      actual = n;
      items.forEach(function (it, j) {
        it.classList.toggle("is-active", j === n);
        it.classList.toggle("is-done", j < n);
        it.setAttribute("aria-selected", String(j === n));
        it.setAttribute("tabindex", j === n ? "0" : "-1");
      });
      panels.forEach(function (p, j) { p.hidden = j !== n; });
      box.style.setProperty("--ciclo-i", n);
    };
    items.forEach(function (it, i) {
      it.addEventListener("click", function () { activar(i); });
      it.addEventListener("keydown", function (e) {
        var paso = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
        if (!paso) return;
        var n = (i + paso + items.length) % items.length;
        activar(n); items[n].focus(); e.preventDefault();
      });
    });
    box.addEventListener("animationend", function (e) {
      if (e.target.classList.contains("ciclo__barra")) activar((actual + 1) % items.length);
    });
    activar(0);
    // Solo corre mientras se ve: si no, al llegar a la sección estaría en
    // cualquier punto y no en el primero.
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { box.classList.toggle("is-corriendo", en.isIntersecting); });
      }, { threshold: 0.3 }).observe(box);
    } else {
      box.classList.add("is-corriendo");
    }
  });

  /* ---- Panel de control de ejemplo del hero (Gobernanza de IA) ------------
     Datos ficticios. Los indicadores se cuentan desde las etapas de la tabla,
     para que el panel sea coherente consigo mismo mientras se mueve. */
  var agentes = $$("[data-agente]");
  if (agentes.length) {
    var ETAPAS = [["Solicitud", "pend"], ["Evaluación", "pend"], ["Aprobación", "pend"], ["Construcción", "obra"], ["Pruebas", "obra"], ["Publicado", "ok"], ["Monitoreo", "ok"], ["Retirado", "fin"]];
    var azar = function (min, max) { return min + Math.random() * (max - min); };
    var golpe = function (el) { el.classList.remove("is-cambio"); void el.offsetWidth; el.classList.add("is-cambio"); };
    var grupoDe = function (li) { return ETAPAS[Number(li.getAttribute("data-etapa")) % ETAPAS.length]; };
    var pintar = function (li) {
      var e = grupoDe(li);
      var est = $(".gov-cat__est", li);
      est.textContent = e[0];
      est.className = "gov-cat__est gov-cat__est--" + e[1];
      // Solo consume lo que está en producción; en pruebas, un poco.
      var uso = e[1] === "ok" ? azar(35, 95) : e[0] === "Pruebas" ? azar(5, 18) : 0;
      $(".gov-cat__uso i", li).style.width = uso.toFixed(0) + "%";
    };
    var kpis = $$("[data-kpi]");
    var contar = function () {
      kpis.forEach(function (k) {
        var n = agentes.filter(function (li) { return grupoDe(li)[1] === k.getAttribute("data-kpi"); }).length;
        if (k.textContent !== String(n)) { k.textContent = String(n); golpe(k); }
      });
    };
    var barras = $("[data-barras]");
    var NBARRAS = 16;
    var altura = function () { return azar(30, 100).toFixed(0) + "%"; };
    if (barras) {
      for (var b = 0; b < NBARRAS; b++) {
        var i = document.createElement("i");
        i.style.height = altura();
        barras.appendChild(i);
      }
    }
    agentes.forEach(pintar);
    contar();
    if (!sinMovimiento) {
      // Salta de dos en dos para que no se lea como una cascada de arriba abajo.
      var turno = 0;
      setInterval(function () {
        if (document.hidden) return;
        var li = agentes[turno % agentes.length];
        turno += 2;
        li.setAttribute("data-etapa", String((Number(li.getAttribute("data-etapa")) + 1) % ETAPAS.length));
        pintar(li);
        golpe(li);
        contar();
      }, 1900);
      // El gráfico corre un día hacia la izquierda y el consumo oscila.
      setInterval(function () {
        if (document.hidden) return;
        if (barras && barras.firstElementChild) {
          var hs = $$("i", barras).map(function (x) { return x.style.height; });
          hs.shift();
          hs.push(altura());
          $$("i", barras).forEach(function (x, j) { x.style.height = hs[j]; });
        }
        agentes.forEach(function (li) { if (grupoDe(li)[1] === "ok") $(".gov-cat__uso i", li).style.width = azar(35, 95).toFixed(0) + "%"; });
      }, 1300);
    }
  }

  /* ---- Contadores que suben al entrar en pantalla ---- */
  var contadores = $$("[data-contar]");
  if (contadores.length && !sinMovimiento && "IntersectionObserver" in window) {
    var ioContar = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        ioContar.unobserve(en.target);
        var el = en.target, meta = Number(el.getAttribute("data-contar")) || 0, t0 = null;
        var paso = function (t) {
          if (t0 === null) t0 = t;
          var p = Math.min(1, (t - t0) / 1400);
          el.textContent = String(Math.round(meta * (1 - Math.pow(1 - p, 3))));
          if (p < 1) requestAnimationFrame(paso);
        };
        requestAnimationFrame(paso);
      });
    }, { threshold: 0.5 });
    contadores.forEach(function (el) { el.textContent = "0"; ioContar.observe(el); });
  }

  /* ---- Filtro de entregables (Gobernanza de IA) ---- */
  var ent = $("[data-ent]");
  if (ent) {
    var listaEnt = $(".gov-ent__lista", ent);
    var chipsEnt = $$(".chip[data-grupo]", ent);
    var itemsEnt = $$("li[data-grupo]", ent);
    chipsEnt.forEach(function (c) {
      c.addEventListener("click", function () {
        var g = c.getAttribute("data-grupo"), k = 0;
        chipsEnt.forEach(function (x) { x.setAttribute("aria-pressed", String(x === c)); });
        itemsEnt.forEach(function (it) {
          var ver = g === "todos" || it.getAttribute("data-grupo") === g;
          it.hidden = !ver;
          if (ver) it.style.setProperty("--k", k++);
        });
        // Reinicia la entrada escalonada también para los que ya se veían.
        listaEnt.classList.remove("is-filtrando");
        void listaEnt.offsetWidth;
        listaEnt.classList.add("is-filtrando");
      });
    });
  }

  /* ---- Formularios -> /api/contacto ---------------------------------------
     Hay exactamente dos en el sitio: el de /contacto/ y el del modal. Los dos
     usan este mismo manejador; antes estaba escrito solo para #form-contacto. */

  // El backend devuelve codigos, no detalle del CRM; aqui se traducen.
  var mensajeError = function (codigo, campos) {
    if (codigo === "campos_invalidos") {
      var etiquetas = { nombre: "tu nombre", correo: "un correo válido", interes: "el tipo de interés", tamano: "el tamaño de la organización" };
      var faltan = (campos || []).map(function (c) { return etiquetas[c] || c; });
      return faltan.length ? "Falta " + faltan.join(" y ") + "." : "Revisa los datos del formulario.";
    }
    if (codigo === "demasiados_envios") return "Recibimos varios envíos desde tu conexión. Espera unos minutos o escríbenos a informacion@witeduca.cl.";
    if (codigo === "captcha_invalido") return "No pudimos verificar que eres una persona. Recarga la página e inténtalo de nuevo.";
    if (codigo === "demasiado_rapido") return "El envío llegó demasiado rápido. Vuelve a apretar Enviar.";
    return "No pudimos enviar tu mensaje. Inténtalo de nuevo o escríbenos directo a informacion@witeduca.cl.";
  };

  /* Conversion de Google Ads. Se dispara solo cuando la API confirmo el envio:
     si se colgara del submit o del clic contariamos tambien los rechazos de
     validacion y los intentos fallidos. */
  var registrarConversion = function () {
    if (typeof gtag !== "function") return;
    gtag("event", "conversion", {
      send_to: "AW-634509758/xcylCP_WkvQcEL6zx64C",
      value: 1.0,
      currency: "CLP"
    });
  };

  var inicioPagina = Date.now();

  var conectarForm = function (form, okBox) {
    if (!form) return;
    var errorBox = $(".form__error", form);
    var submit = $(".form__submit", form);
    var showError = function (msg) { errorBox.textContent = msg; errorBox.hidden = false; };

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (submit.disabled) return;
      errorBox.hidden = true;
      submit.disabled = true;
      var original = submit.textContent;
      submit.textContent = "Enviando…";
      submit.classList.add("is-enviando");

      // Piso de duracion del estado de carga. Si la API contesta en 150 ms el
      // aro alcanza a parpadear y se lee como un salto raro, no como que se
      // envio. Con esto siempre se ve que algo paso.
      var inicio = Date.now();
      var MINIMO_VISIBLE = 500;
      // El token de Turnstile se consume en cada intento. Sin este reset, un
      // reintento despues de un error fallaria siempre con captcha_invalido.
      var resetCaptcha = function () {
        if (window.turnstile && typeof window.turnstile.reset === "function") {
          try { window.turnstile.reset(); } catch (e) { /* widget aun no listo */ }
        }
      };

      var restaurar = function () {
        var falta = Math.max(0, MINIMO_VISIBLE - (Date.now() - inicio));
        setTimeout(function () {
          submit.disabled = false;
          submit.classList.remove("is-enviando");
          submit.textContent = original;
        }, falta);
      };

      var datos = {};
      new FormData(form).forEach(function (v, k) { datos[k] = v; });
      datos.origen = location.pathname + location.search;
      datos.referente = document.referrer || "";
      datos.llenado_ms = Date.now() - (Number(form.dataset.abierto) || inicioPagina);

      fetch("/api/contacto", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos)
      })
        .then(function (res) { return res.json().catch(function () { return {}; }).then(function (data) { return { res: res, data: data }; }); })
        .then(function (r) {
          var falta = Math.max(0, MINIMO_VISIBLE - (Date.now() - inicio));
          return new Promise(function (listo) { setTimeout(listo, falta); }).then(function () { return r; });
        })
        .then(function (r) {
          if (r.res.ok && r.data.ok) {
            registrarConversion();
            form.hidden = true;
            if (okBox) okBox.hidden = false;
            // En el modal la cabecera sobra una vez enviado: si no, quedan dos
            // titulos, "Cuentanos que necesitas" y el del mensaje de exito.
            var cajaModal = form.closest(".modal");
            var cab = cajaModal && $(".modal__cab", cajaModal);
            if (cab) cab.hidden = true;
          } else {
            showError(mensajeError(r.data.error, r.data.campos));
            resetCaptcha();
          }
        })
        .catch(function () { showError(mensajeError()); resetCaptcha(); })
        .then(restaurar);
    });
  };

  var ponerInteres = function (form, valor) {
    var sel = $("select[name='interes']", form);
    if (!sel || !valor) return false;
    var hay = $$("option", sel).some(function (o) { return o.value === valor; });
    if (hay) sel.value = valor;
    return hay;
  };

  /* ---- Formulario de /contacto/ ---- */
  var formContacto = $("#form-contacto");
  if (formContacto) {
    conectarForm(formContacto, $(".form-card .form__ok"));

    // Interes y detalle precargados desde la URL, para los enlaces que llegan
    // aqui sin pasar por el modal (y para cuando no hay JavaScript).
    var params = new URLSearchParams(location.search);
    ponerInteres(formContacto, params.get("interes"));
    var detalleParam = params.get("detalle");
    var taMensaje = $("textarea[name='mensaje']", formContacto);
    if (detalleParam && taMensaje && !taMensaje.value) {
      taMensaje.value = detalleParam.slice(0, 2000);
    }
  }

  /* ---- Modal: el segundo formulario --------------------------------------
     Se abre desde cualquier [data-form="<interes>"]. Esos botones conservan su
     href a /contacto/?interes=..., asi que sin JavaScript siguen funcionando
     como enlace normal: aqui solo se intercepta el clic. */
  var modal = $("#modal-form");
  var formModal = $("#form-modal");
  if (modal && formModal) {
    var okModal = $(".form__ok", modal);
    var sobre = $("[data-modal-sobre]", modal);
    var disparador = null;
    conectarForm(formModal, okModal);

    var foco = function () {
      return $$("a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled])", modal)
        .filter(function (el) { return el.offsetParent !== null; });
    };

    var abrir = function (valor, origen) {
      disparador = origen || null;
      // Cada apertura parte limpia: el pedido es que vuelva a pedir los datos.
      formModal.reset();
      formModal.hidden = false;
      if (okModal) okModal.hidden = true;
      var cab = $(".modal__cab", modal);
      if (cab) cab.hidden = false;
      formModal.dataset.abierto = String(Date.now());
      if (window.turnstile && typeof window.turnstile.reset === "function") {
        try { window.turnstile.reset(); } catch (e) { /* widget aun no listo */ }
      }
      var err = $(".form__error", formModal);
      if (err) err.hidden = true;

      var ok = ponerInteres(formModal, valor);
      if (sobre) sobre.textContent = ok ? valor : "";

      modal.hidden = false;
      document.body.classList.add("modal-abierto");
      var campos = foco();
      if (campos.length) campos[campos.length > 1 ? 1 : 0].focus();
    };

    var cerrar = function () {
      modal.hidden = true;
      document.body.classList.remove("modal-abierto");
      if (disparador && disparador.focus) disparador.focus();
      disparador = null;
    };

    document.addEventListener("click", function (e) {
      var boton = e.target.closest && e.target.closest("[data-form]");
      if (boton) {
        e.preventDefault();
        abrir(boton.getAttribute("data-form"), boton);
        return;
      }
      if (e.target.closest && e.target.closest("[data-modal-cerrar]")) {
        e.preventDefault();
        cerrar();
      }
    });

    document.addEventListener("keydown", function (e) {
      if (modal.hidden) return;
      if (e.key === "Escape") { e.preventDefault(); cerrar(); return; }
      if (e.key !== "Tab") return;
      // Trampa de foco: mientras el modal esta abierto, Tab no sale de la caja.
      var campos = foco();
      if (!campos.length) return;
      var primero = campos[0], ultimo = campos[campos.length - 1];
      if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
      else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
    });
  }
})();
