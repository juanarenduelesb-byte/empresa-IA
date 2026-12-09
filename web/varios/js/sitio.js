// Varios · comportamiento de la web (W2). Sin librerías.
// El nombre de la empresa es provisional (M-002): se cambia aquí y en el HTML (ver README).
const MARCA = "Varios";

(() => {
  const raiz = document.documentElement;
  const reducir = window.matchMedia("(prefers-reduced-motion: reduce)");

  // Nombre de la marca en todo elemento con data-marca y al final del título
  document.querySelectorAll("[data-marca]").forEach((el) => {
    el.textContent = el.dataset.marca === "minuscula" ? MARCA.toLowerCase() : MARCA;
  });
  document.title = document.title.replace(/\|\s*[^|]+$/, "| " + MARCA);

  // Modo claro u oscuro: Sistema, Claro u Oscuro, recordado si el navegador deja
  const leer = () => { try { return localStorage.getItem("tema") || "sistema"; } catch (e) { return "sistema"; } };
  const guardar = (v) => { try { v === "sistema" ? localStorage.removeItem("tema") : localStorage.setItem("tema", v); } catch (e) { /* sin almacenamiento */ } };
  const aplicar = (v) => {
    if (v === "claro") raiz.dataset.theme = "light";
    else if (v === "oscuro") raiz.dataset.theme = "dark";
    else delete raiz.dataset.theme;
  };
  const actual = leer();
  document.querySelectorAll('.tema input[name="tema"]').forEach((input) => {
    input.checked = input.value === actual;
    input.addEventListener("change", () => { aplicar(input.value); guardar(input.value); });
  });

  // Cabecera: fondo y línea solo cuando se ha bajado
  const cabecera = document.querySelector(".cabecera");
  if (cabecera) {
    const marcar = () => cabecera.classList.toggle("bajada", window.scrollY > 8);
    marcar();
    window.addEventListener("scroll", marcar, { passive: true });
  }

  // Menú en pantallas estrechas
  const botonMenu = document.querySelector(".boton-menu");
  const nav = document.getElementById("menu");
  if (botonMenu && nav) {
    const cerrar = (devolverFoco) => {
      nav.classList.remove("abierta");
      botonMenu.setAttribute("aria-expanded", "false");
      botonMenu.textContent = "Menú";
      document.body.classList.remove("menu-abierto");
      if (devolverFoco) botonMenu.focus();
    };
    botonMenu.addEventListener("click", () => {
      const abrir = botonMenu.getAttribute("aria-expanded") !== "true";
      if (!abrir) return cerrar(false);
      nav.classList.add("abierta");
      botonMenu.setAttribute("aria-expanded", "true");
      botonMenu.textContent = "Cerrar";
      document.body.classList.add("menu-abierto");
      const primero = nav.querySelector("a");
      if (primero) primero.focus();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && nav.classList.contains("abierta")) cerrar(true);
    });
    nav.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => cerrar(false)));
    window.matchMedia("(min-width: 820px)").addEventListener("change", (e) => { if (e.matches) cerrar(false); });
  }

  // Entradas al llegar a cada sección (una sola vez)
  const vistos = document.querySelectorAll("[data-entra], .fases");
  if ("IntersectionObserver" in window && !reducir.matches) {
    const obs = new IntersectionObserver((entradas) => {
      entradas.forEach((en) => {
        if (en.isIntersecting) { en.target.classList.add("visto"); obs.unobserve(en.target); }
      });
    }, { rootMargin: "0px 0px -12% 0px", threshold: 0.05 });
    vistos.forEach((el) => obs.observe(el));
  } else {
    vistos.forEach((el) => el.classList.add("visto"));
  }

  // El expediente: las filas se completan una a una y la última espera a una persona
  document.querySelectorAll(".exp[data-animar]").forEach((exp) => {
    const filas = exp.querySelectorAll(".fila");
    const terminar = () => { filas.forEach((f) => f.classList.add("hecha")); exp.classList.add("lista"); };
    if (reducir.matches) return terminar();
    let i = 0;
    const paso = () => {
      if (i < filas.length) { filas[i].classList.add("hecha"); i += 1; setTimeout(paso, 400); }
      else exp.classList.add("lista");
    };
    setTimeout(paso, 500);
  });

  // Aprobar: el sello aparece en el sitio del botón. No vuelve a empezar solo.
  document.querySelectorAll("[data-aprobar]").forEach((boton) => {
    boton.addEventListener("click", () => {
      const caja = boton.closest(".exp-decision");
      const sello = caja && caja.querySelector(".sello");
      const estado = caja && caja.querySelector("[data-estado]");
      if (!sello) return;
      boton.hidden = true;
      sello.hidden = false;
      if (estado) estado.textContent = "Aprobado. Ya puede enviarse al portal.";
      sello.setAttribute("tabindex", "-1");
      sello.focus({ preventScroll: true });
    });
  });

  // Pestañas de sectores (con flechas del teclado)
  document.querySelectorAll("[data-pestanas]").forEach((grupo) => {
    const pestanas = Array.from(grupo.querySelectorAll('[role="tab"]'));
    const elegir = (p, foco) => {
      pestanas.forEach((otra) => {
        const activa = otra === p;
        otra.setAttribute("aria-selected", String(activa));
        otra.tabIndex = activa ? 0 : -1;
        const panel = document.getElementById(otra.getAttribute("aria-controls"));
        if (panel) panel.hidden = !activa;
      });
      if (foco) p.focus();
    };
    pestanas.forEach((p, i) => {
      p.addEventListener("click", () => elegir(p, false));
      p.addEventListener("keydown", (e) => {
        const vertical = window.matchMedia("(min-width: 1024px)").matches;
        const sig = vertical ? "ArrowDown" : "ArrowRight";
        const ant = vertical ? "ArrowUp" : "ArrowLeft";
        let n = null;
        if (e.key === sig) n = (i + 1) % pestanas.length;
        else if (e.key === ant) n = (i - 1 + pestanas.length) % pestanas.length;
        else if (e.key === "Home") n = 0;
        else if (e.key === "End") n = pestanas.length - 1;
        if (n !== null) { e.preventDefault(); elegir(pestanas[n], true); }
      });
    });
    const inicial = pestanas.find((p) => p.getAttribute("aria-selected") === "true") || pestanas[0];
    if (inicial) elegir(inicial, false);
  });
})();
