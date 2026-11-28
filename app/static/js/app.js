/* ============================================================================
   TechDev · webapp pública
   Una sola carga: las pestañas piden su contenido por AJAX y se pinta en JS.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const el = (tag, className = "") => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    return node;
  };
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const PANELS = ["servicios", "aplicaciones", "blog", "contactos"];
  const ENDPOINTS = {
    servicios: "/api/services",
    aplicaciones: "/api/apps",
    blog: "/api/blog",
    contactos: "/api/contacts",
  };
  const TITLES = {
    servicios: "Servicios · TechDev",
    aplicaciones: "Aplicaciones · TechDev",
    blog: "Blog · TechDev",
    contactos: "Contactos · TechDev",
  };
  const CONTACT_ICONS = {
    phone: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 3.5h3l1.5 4-2 1.5a12 12 0 0 0 6 6l1.5-2 4 1.5v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.5 5.7a2 2 0 0 1 2-2.2Z"/></svg>',
    email: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.4"/><path d="m4 7 8 6 8-6"/></svg>',
    whatsapp: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12.04 2a9.9 9.9 0 0 0-8.5 15l-1.3 4.8 4.9-1.3A9.9 9.9 0 1 0 12.04 2Zm5.8 14.1c-.24.68-1.4 1.3-1.93 1.35-.53.06-1.02.24-3.45-.72-2.9-1.15-4.72-4.14-4.86-4.33-.14-.19-1.15-1.55-1.15-2.95 0-1.4.73-2.09 1-2.38.24-.27.55-.34.73-.34l.53.01c.17 0 .4-.06.62.48l.85 2.05c.07.15.12.32.02.5l-.35.5-.5.55c-.17.17-.34.35-.15.68.19.32.84 1.39 1.8 2.25 1.24 1.1 2.27 1.44 2.6 1.6.32.17.5.14.7-.08l.9-1.05c.22-.27.4-.2.68-.12l1.93.9c.28.13.47.2.54.32.07.12.07.7-.16 1.36Z"/></svg>',
    telegram: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 4 3 11l5 1.8L10 20l3.2-4.2L18 19l3-15Z"/><path d="m8 12.8 8.5-6.3-5.4 7"/></svg>',
  };

  /* ------------------------------------------------------------ arranque */
  const boot = document.getElementById("boot");
  const bootBar = boot ? $("[data-boot-bar]", boot) : null;
  let bootFinished = false;
  let bootTimer = 0;

  const finishBoot = () => {
    if (!boot || bootFinished) return;
    bootFinished = true;
    window.clearInterval(bootTimer);
    if (bootBar) bootBar.style.width = "100%";
    window.setTimeout(() => boot.classList.add("is-done"), 220);
  };

  if (boot) {
    let progress = 12;
    if (bootBar) bootBar.style.width = "12%";
    bootTimer = window.setInterval(() => {
      progress = Math.min(progress + Math.random() * 11, 88);
      if (bootBar) bootBar.style.width = `${progress}%`;
    }, 120);
    if (document.readyState === "complete") finishBoot();
    else window.addEventListener("load", finishBoot, { once: true });
    window.setTimeout(finishBoot, 3500);
  }

  /* ------------------------------------------------- cielo estrellado */
  const starfield = $("[data-starfield]");
  if (starfield) {
    let seed = 20261128;
    const random = () => {
      seed = (seed * 1103515245 + 12345) % 2147483648;
      return seed / 2147483648;
    };
    const fragment = document.createDocumentFragment();
    for (let i = 0; i < 72; i += 1) {
      const star = el("span", "star");
      const radius = 0.7 + random() * 0.5;
      const duration = 7 + random() * 8;
      star.style.setProperty("--x", `${(random() * 99.4).toFixed(2)}%`);
      star.style.setProperty("--y", `${(2 + random() * 92).toFixed(2)}%`);
      star.style.setProperty("--r", `${radius.toFixed(2)}px`);
      star.style.setProperty("--dur", `${duration.toFixed(1)}s`);
      star.style.setProperty("--delay", `${(-random() * duration).toFixed(1)}s`);
      star.style.setProperty(
        "--tint",
        random() > 0.72 ? "rgba(206, 228, 248, 0.85)" : "rgba(255, 255, 255, 0.9)"
      );
      fragment.appendChild(star);
    }
    starfield.appendChild(fragment);
  }

  /* ------------------------------------------- brillo que sigue al puntero */
  const glowSelector = ".card, .contact-card";
  let glowing = null;
  const paintGlow = (box, event) => {
    if (glowing && glowing !== box) glowing.classList.remove("is-glowing");
    glowing = box;
    if (!box || !event) return;
    const rect = box.getBoundingClientRect();
    const x = Math.min(Math.max((event.clientX - rect.left) / Math.max(rect.width, 1), 0), 1);
    const y = Math.min(Math.max((event.clientY - rect.top) / Math.max(rect.height, 1), 0), 1);
    box.style.setProperty("--mx", `${(x * 100).toFixed(1)}%`);
    box.style.setProperty("--my", `${(y * 100).toFixed(1)}%`);
    box.classList.add("is-glowing");
  };
  const boxUnderPoint = (event) => {
    const node = document.elementFromPoint(event.clientX, event.clientY);
    return node && node.closest ? node.closest(glowSelector) : null;
  };
  document.addEventListener(
    "pointerdown",
    (event) => {
      const box = boxUnderPoint(event);
      if (box) paintGlow(box, event);
    },
    { passive: true }
  );
  document.addEventListener(
    "pointermove",
    (event) => {
      if (event.pointerType === "mouse") {
        const box = event.target instanceof Element ? event.target.closest(glowSelector) : null;
        paintGlow(box, event);
      } else if (event.buttons === 0) {
        paintGlow(null, event);
      } else {
        paintGlow(boxUnderPoint(event), event);
      }
    },
    { passive: true }
  );
  const clearGlow = () => paintGlow(null, null);
  ["pointerup", "pointercancel", "pointerleave"].forEach((name) =>
    document.addEventListener(name, clearGlow, { passive: true })
  );
  window.addEventListener("blur", clearGlow);

  /* ------------------------------------------------------------- avisos */
  const toast = document.getElementById("toast");
  let toastTimer = 0;
  const showToast = (message) => {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 2800);
  };

  /* ----------------------------------------------------------- carrusel */
  const buildCarousel = (images, alt, { autoplay = false, interval = 2000 } = {}) => {
    const wrap = el("div", "carousel");
    if (!images || !images.length) {
      const placeholder = el("div", "carousel__placeholder");
      const letter = el("span", "carousel__letter");
      letter.textContent = (alt || "TechDev").trim().charAt(0).toUpperCase();
      placeholder.append(letter);
      wrap.append(placeholder);
      return wrap;
    }

    const viewport = el("div", "carousel__viewport");
    const track = el("div", "carousel__track");
    images.forEach((src, index) => {
      const img = new Image();
      img.src = src;
      img.alt = `${alt} — imagen ${index + 1}`;
      img.loading = index === 0 ? "eager" : "lazy";
      img.decoding = "async";
      track.append(img);
    });
    viewport.append(track);
    wrap.append(viewport);

    if (images.length > 1) {
      let index = 0;
      const dots = el("div", "carousel__dots");
      const dotButtons = images.map((_, dotIndex) => {
        const dot = el("button", "carousel__dot");
        dot.type = "button";
        dot.setAttribute("aria-label", `Ir a la imagen ${dotIndex + 1}`);
        dot.addEventListener("click", (event) => {
          event.preventDefault();
          event.stopPropagation();
          update(dotIndex);
          startAuto();
        });
        dots.append(dot);
        return dot;
      });

      const update = (next) => {
        index = (next + images.length) % images.length;
        track.style.transform = `translateX(-${index * 100}%)`;
        dotButtons.forEach((dot, dotIndex) => dot.classList.toggle("active", dotIndex === index));
      };

      const prev = el("button", "carousel__nav carousel__nav--prev");
      prev.type = "button";
      prev.setAttribute("aria-label", "Imagen anterior");
      prev.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
      prev.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        update(index - 1);
        startAuto();
      });

      const next = el("button", "carousel__nav carousel__nav--next");
      next.type = "button";
      next.setAttribute("aria-label", "Imagen siguiente");
      next.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>';
      next.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        update(index + 1);
        startAuto();
      });

      let autoTimer = 0;
      const stopAuto = () => {
        if (autoTimer) {
          window.clearInterval(autoTimer);
          autoTimer = 0;
        }
      };
      const startAuto = () => {
        stopAuto();
        if (!autoplay || reduceMotion || document.hidden) return;
        autoTimer = window.setInterval(() => update(index + 1), interval);
      };
      const onVisibility = () => {
        if (document.hidden) stopAuto();
        else startAuto();
      };

      viewport.append(prev, next);
      wrap.append(dots);
      wrap.__stopAuto = () => {
        stopAuto();
        document.removeEventListener("visibilitychange", onVisibility);
      };
      document.addEventListener("visibilitychange", onVisibility);
      update(0);
      startAuto();
    }
    return wrap;
  };

  /* ------------------------------------------------------------- tarjetas */
  const emptyState = (container, message) => {
    container.innerHTML = "";
    const box = el("div", "empty card");
    box.innerHTML =
      '<span class="empty__icon" aria-hidden="true">' +
      '<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h10"/></svg>' +
      "</span>";
    const text = el("p", "muted");
    text.textContent = message;
    box.append(text);
    container.append(box);
  };

  const errorState = (container, message, tab) => {
    container.innerHTML = "";
    const box = el("div", "empty card");
    const icon = el("span", "empty__icon");
    icon.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 8v5M12 17h.01"/><circle cx="12" cy="12" r="9"/></svg>';
    const text = el("p", "muted");
    text.textContent = message;
    const retry = el("button", "btn btn-ghost btn-sm");
    retry.type = "button";
    retry.textContent = "Reintentar";
    retry.addEventListener("click", () => loadTab(tab, { force: true }));
    box.append(icon, text, retry);
    container.append(box);
  };

  const tagBadge = (text) => {
    if (!text) return null;
    const badge = el("span", "tag-badge");
    badge.textContent = text;
    return badge;
  };

  const renderServices = (services) => {
    const grid = $('[data-list="services"]');
    if (!grid) return;
    if (!services.length) {
      emptyState(grid, "Muy pronto publicaremos nuestros servicios.");
      return;
    }
    grid.innerHTML = "";
    services.forEach((service, index) => {
      const card = el("article", "card service-card");
      const media = el("div", "service-card__media");
      if (service.image_url) {
        const img = new Image();
        img.src = service.image_url;
        img.alt = service.title;
        img.loading = index < 2 ? "eager" : "lazy";
        media.append(img);
      } else {
        media.classList.add("service-card__media--plain");
        const mark = el("span", "service-card__mark");
        mark.textContent = String(index + 1).padStart(2, "0");
        media.append(mark);
      }
      card.append(media);

      const body = el("div", "service-card__body");
      const title = el("h3", "service-card__title");
      title.textContent = service.title;
      const description = el("p", "service-card__text muted");
      description.textContent = service.description;
      body.append(title, description);

      if (service.link_url) {
        const link = el("a", "service-card__link");
        link.href = service.link_url;
        if (service.link_url.startsWith("#")) {
          link.dataset.tabLink = service.link_url.replace(/^#\/?/, "");
        } else {
          link.target = "_blank";
          link.rel = "noopener noreferrer";
        }
        link.innerHTML = "<span></span>";
        const label = link.firstElementChild;
        label.textContent = service.link_label || "Ver más";
        const arrow = el("span", "service-card__arrow");
        arrow.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>';
        link.append(arrow);
        body.append(link);
      }

      card.append(body);
      grid.append(card);
    });
  };

  const fillPrice = (node, app) => {
    const display = app.price_display || (app.price || "").trim() || "RESERVADO";
    const state = app.price_state || (display === "RESERVADO" ? "reserved" : "custom");
    node.textContent = display;
    if (state !== "custom") node.classList.add(`is-${state}`);
  };

  const priceBlock = (app) => {
    const price = el("div", "price");
    const label = el("span", "price__label");
    label.textContent = "Precio";
    const value = el("strong", "price__value");
    fillPrice(value, app);
    price.append(label, value);
    return price;
  };

  const renderApps = (apps) => {
    const grid = $('[data-list="apps"]');
    if (!grid) return;
    if (!apps.length) {
      emptyState(grid, "Todavía no hay aplicaciones publicadas. Vuelve pronto.");
      return;
    }
    grid.innerHTML = "";
    apps.forEach((app) => {
      const card = el("article", "card media-card");
      const media = el("div", "media-card__media");
      media.append(buildCarousel(app.images, app.title));
      const badge = tagBadge(app.tag);
      if (badge) media.append(badge);
      card.append(media);

      const body = el("div", "media-card__body");
      const title = el("h3", "media-card__title");
      title.textContent = app.title;
      const description = el("p", "media-card__text clamp");
      description.textContent = app.description;
      body.append(title, description);

      const footer = el("div", "media-card__footer");
      const price = priceBlock(app);

      const contact = el("a", "btn btn-primary btn-sm");
      contact.href = app.contact_href || "#contactos";
      contact.innerHTML = "<span>Contactar</span>";
      contact.append(
        (() => {
          const svg = el("span");
          svg.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6"/></svg>';
          return svg.firstElementChild;
        })()
      );
      if (app.contact_external) {
        contact.target = "_blank";
        contact.rel = "noopener noreferrer";
      } else {
        contact.dataset.tabLink = "contactos";
      }

      const open = el("button", "btn btn-soft btn-sm");
      open.type = "button";
      open.dataset.detailOpen = "app";
      open.dataset.detailId = String(app.id);
      open.setAttribute("aria-haspopup", "dialog");
      open.innerHTML = "<span>Ver más</span>";

      const actions = el("div", "media-card__actions");
      actions.append(open, contact);
      footer.append(price, actions);
      body.append(footer);
      card.append(body);
      grid.append(card);
    });
  };

  const renderPosts = (posts) => {
    const grid = $('[data-list="posts"]');
    if (!grid) return;
    if (!posts.length) {
      emptyState(grid, "Aún no hay publicaciones en el blog.");
      return;
    }
    grid.innerHTML = "";
    posts.forEach((post) => {
      const card = el("article", "card media-card");
      const media = el("div", "media-card__media");
      media.append(buildCarousel(post.images, post.title));
      const badge = tagBadge(post.tag);
      if (badge) media.append(badge);
      card.append(media);

      const body = el("div", "media-card__body");
      const title = el("h3", "media-card__title");
      title.textContent = post.title;
      const description = el("p", "media-card__text clamp");
      description.textContent = post.excerpt || "Sin resumen disponible.";
      body.append(title, description);

      const footer = el("div", "media-card__footer");
      const open = el("button", "btn btn-soft btn-sm");
      open.type = "button";
      open.dataset.detailOpen = "post";
      open.dataset.detailId = String(post.id);
      open.setAttribute("aria-haspopup", "dialog");
      open.innerHTML = "<span>Ver más</span>";
      const arrow = el("span");
      arrow.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6"/></svg>';
      open.append(arrow.firstElementChild);
      footer.append(open);
      body.append(footer);
      card.append(body);
      grid.append(card);
    });
  };

  const renderContacts = (data) => {
    const grid = $('[data-list="contacts"]');
    if (!grid) return;
    const contacts = data.contacts || [];
    if (!contacts.length) {
      emptyState(grid, "Los datos de contacto se publicarán pronto.");
      return;
    }
    grid.innerHTML = "";
    contacts.forEach((contact) => {
      const card = el("button", "contact-card card");
      card.type = "button";
      if (contact.href) {
        card.dataset.contactHref = contact.href;
        card.dataset.contactExternal = contact.external ? "true" : "false";
        card.setAttribute("aria-label", `${contact.label}: ${contact.action}`);
      } else {
        card.classList.add("is-disabled");
        card.disabled = true;
        card.setAttribute("aria-disabled", "true");
      }

      const icon = el("span", "contact-card__icon");
      icon.innerHTML = CONTACT_ICONS[contact.key] || CONTACT_ICONS.email;

      const body = el("span", "contact-card__body");
      const label = el("span", "contact-card__label");
      label.textContent = contact.label;
      const value = el("strong", "contact-card__value");
      value.textContent = contact.value;
      const hint = el("span", "contact-card__hint");
      hint.textContent = contact.hint;
      body.append(label, value, hint);

      const action = el("span", "contact-card__action");
      action.textContent = contact.action;
      const arrow = el("span");
      arrow.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7M8 7h9v9"/></svg>';
      action.append(arrow.firstElementChild);

      card.append(icon, body, action);
      grid.append(card);
    });

    const whatsapp = (data.links || {}).whatsapp;
    if (whatsapp) {
      $$("[data-whatsapp-link]").forEach((link) => {
        link.href = whatsapp;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      });
    }
  };

  /* -------------------------------------------------------- carga por AJAX */
  const loadedAt = new Map();
  const requests = new Map();
  let currentTab = "servicios";

  function loadTab(tab, { force = false } = {}) {
    const endpoint = ENDPOINTS[tab];
    if (!endpoint) return Promise.resolve();
    const age = Date.now() - (loadedAt.get(tab) || 0);
    if (!force && age < 20000) return Promise.resolve();
    if (requests.has(tab)) return requests.get(tab);

    const request = fetch(endpoint, {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data) => {
        if (tab === "servicios") renderServices(data.services || []);
        else if (tab === "aplicaciones") renderApps(data.apps || []);
        else if (tab === "blog") renderPosts(data.posts || []);
        else renderContacts(data);
        loadedAt.set(tab, Date.now());
      })
      .catch(() => {
        if (!loadedAt.get(tab)) {
          const selectors = {
            servicios: '[data-list="services"]',
            aplicaciones: '[data-list="apps"]',
            blog: '[data-list="posts"]',
            contactos: '[data-list="contacts"]',
          };
          const grid = $(selectors[tab]);
          if (grid) errorState(grid, "No se pudo cargar el contenido. Revisa tu conexión.", tab);
        }
      })
      .finally(() => requests.delete(tab));

    requests.set(tab, request);
    return request;
  }

  /* ------------------------------------------------------------- pestañas */
  function setTab(tab, { push = false, scroll = true } = {}) {
    if (!PANELS.includes(tab)) tab = "servicios";
    currentTab = tab;

    $$("[data-panel]").forEach((panel) => {
      panel.hidden = panel.dataset.panel !== tab;
    });
    $$("[data-tab]").forEach((link) => {
      const active = link.dataset.tab === tab;
      link.classList.toggle("active", active);
      link.setAttribute("aria-selected", active ? "true" : "false");
      link.tabIndex = active ? 0 : -1;
    });

    if (push) {
      const target = `#${tab}`;
      if (window.location.hash !== target) {
        window.history.pushState({ tab }, "", target);
      }
    }
    if (scroll) {
      window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
    }
    document.title = TITLES[tab] || TITLES.servicios;
    loadTab(tab);
  }

  const tabFromHash = () => {
    const raw = (window.location.hash || "").replace(/^#\/?/, "").toLowerCase();
    return PANELS.includes(raw) ? raw : "servicios";
  };

  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-tab-link], a[href^='#']");
    if (!link) return;
    const tab =
      link.dataset.tabLink || (link.getAttribute("href") || "").replace(/^#\/?/, "");
    if (!PANELS.includes(tab)) return;
    event.preventDefault();
    setTab(tab, { push: true });
  });

  window.addEventListener("popstate", () => setTab(tabFromHash(), { push: false }));
  window.addEventListener("hashchange", () => setTab(tabFromHash(), { push: false }));

  /* ----------------------------------------------- ventana del blog (modal) */
  const dialog = document.getElementById("detail-dialog");
  let lastFocus = null;
  let closing = false;
  let closeTimer = 0;

  const setDetailLoading = (kind) => {
    const kindNode = $("[data-detail-kind]");
    if (kindNode) kindNode.textContent = kind === "app" ? "Aplicación" : "Publicación";
    const media = $("[data-detail-media]");
    if (media) {
      const previous = $(".carousel", media);
      if (previous && typeof previous.__stopAuto === "function") previous.__stopAuto();
      media.innerHTML = "";
      media.hidden = true;
    }
    const tag = $("[data-detail-tag]");
    if (tag) tag.hidden = true;
    const title = $("[data-detail-title]");
    if (title) title.textContent = "Cargando…";
    const price = $("[data-detail-price]");
    if (price) {
      price.innerHTML = "";
      price.hidden = true;
    }
    const actions = $("[data-detail-actions]");
    if (actions) {
      actions.innerHTML = "";
      actions.hidden = true;
    }
    const body = $("[data-detail-body]");
    if (body) {
      body.innerHTML = "";
      const loading = el("p", "muted");
      loading.textContent = "Cargando…";
      body.append(loading);
    }
  };

  const paragraphs = (text) => {
    const parts = String(text || "")
      .split(/\n{2,}/)
      .map((part) => part.trim().replace(/\s*\n\s*/g, " "))
      .filter(Boolean);
    return parts
      .map((part) => {
        const node = el("p");
        node.textContent = part;
        return node.outerHTML;
      })
      .join("");
  };

  const fillDetail = (kind, data) => {
    const scroll = $("[data-detail-scroll]");
    if (scroll) scroll.scrollTop = 0;

    const media = $("[data-detail-media]");
    if (media) {
      const previous = $(".carousel", media);
      if (previous && typeof previous.__stopAuto === "function") previous.__stopAuto();
      media.innerHTML = "";
      if (data.images && data.images.length) {
        media.append(buildCarousel(data.images, data.title, { autoplay: true }));
        media.hidden = false;
      } else {
        media.hidden = true;
      }
    }

    const tag = $("[data-detail-tag]");
    if (tag) {
      tag.textContent = data.tag || "";
      tag.hidden = !data.tag;
    }
    const title = $("[data-detail-title]");
    if (title) title.textContent = data.title || "";

    const price = $("[data-detail-price]");
    if (price) {
      price.innerHTML = "";
      if (kind === "app") {
        price.append(priceBlock(data));
        price.hidden = false;
      } else {
        price.hidden = true;
      }
    }

    const body = $("[data-detail-body]");
    if (body) {
      if (kind === "app") {
        body.innerHTML =
          paragraphs(data.description) ||
          '<p class="muted">Esta aplicación todavía no tiene descripción.</p>';
      } else {
        body.innerHTML = data.html || "";
        if (!data.html) {
          body.innerHTML =
            '<p class="muted">Esta publicación todavía no tiene contenido.</p>';
        }
      }
    }

    const actions = $("[data-detail-actions]");
    if (actions) {
      actions.innerHTML = "";
      if (kind === "app" && data.contact_href) {
        const contact = el("button", "btn btn-primary");
        contact.type = "button";
        contact.dataset.detailContact = data.contact_href;
        contact.dataset.detailContactExternal = data.contact_external ? "true" : "false";
        contact.innerHTML = "<span>Contactar</span>";
        actions.append(contact);
        actions.hidden = false;
      } else {
        actions.hidden = true;
      }
    }
  };

  const openDetail = (kind, id) => {
    if (!dialog) return;
    lastFocus = document.activeElement;
    closing = false;
    window.clearTimeout(closeTimer);
    setDetailLoading(kind);
    document.body.classList.add("has-dialog");
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    window.requestAnimationFrame(() => {
      dialog.classList.add("is-visible");
    });

    const url =
      kind === "app"
        ? `/api/apps/${encodeURIComponent(id)}`
        : `/api/blog/${encodeURIComponent(id)}`;
    fetch(url, {
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data) => fillDetail(kind, kind === "app" ? data.app || {} : data.post || {}))
      .catch(() => {
        const body = $("[data-detail-body]");
        if (body) {
          body.innerHTML = "";
          const message = el("p", "muted");
          message.textContent = "No se pudo abrir esta ventana. Inténtalo de nuevo.";
          body.append(message);
        }
      });
  };

  const closeDetail = () => {
    if (!dialog || !dialog.open || closing) return;
    closing = true;
    dialog.classList.remove("is-visible");
    const done = () => {
      closing = false;
      if (dialog.open) {
        if (typeof dialog.close === "function") dialog.close();
        else dialog.removeAttribute("open");
      }
      document.body.classList.remove("has-dialog");
      const carousel = $(".carousel", dialog);
      if (carousel && typeof carousel.__stopAuto === "function") carousel.__stopAuto();
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    };
    if (reduceMotion) done();
    else closeTimer = window.setTimeout(done, 340);
  };

  document.addEventListener("click", (event) => {
    const trigger = event.target.closest("[data-detail-open]");
    if (trigger) {
      openDetail(trigger.dataset.detailOpen, trigger.dataset.detailId);
      return;
    }

    // Las tarjetas de contacto son botones: el navegador no las reconoce como
    // enlace y no muestra su menú al mantener pulsado.
    const contactCard = event.target.closest("[data-contact-href]");
    if (contactCard) {
      const href = contactCard.dataset.contactHref;
      if (contactCard.dataset.contactExternal === "true") {
        window.open(href, "_blank", "noopener,noreferrer");
      } else {
        window.location.href = href;
      }
      return;
    }

    if (!dialog || !dialog.open) return;
    if (event.target.closest("[data-detail-close]")) {
      closeDetail();
      return;
    }
    const contactButton = event.target.closest("[data-detail-contact]");
    if (contactButton) {
      const href = contactButton.dataset.detailContact;
      closeDetail();
      if (contactButton.dataset.detailContactExternal === "true") {
        window.open(href, "_blank", "noopener,noreferrer");
      } else if (href.startsWith("#")) {
        setTab(href.replace(/^#\/?/, ""), { push: true });
      } else {
        window.location.href = href;
      }
      return;
    }
    // Un toque fuera de la hoja (el fondo oscuro) también cierra.
    const sheet = $(".detail-sheet", dialog);
    if (sheet && !sheet.contains(event.target)) closeDetail();
  });

  dialog?.addEventListener("cancel", (event) => {
    event.preventDefault();
    closeDetail();
  });

  document.addEventListener("click", async (event) => {
    const button = event.target.closest("[data-copy-code]");
    if (!button) return;
    const code = button.closest(".md-code")?.querySelector("code");
    if (!code) return;
    try {
      await navigator.clipboard.writeText(code.textContent || "");
      button.textContent = "Copiado";
    } catch (error) {
      button.textContent = "No disponible";
    }
    window.setTimeout(() => {
      button.textContent = "Copiar";
    }, 1800);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !dialog || !dialog.open) return;
    event.preventDefault();
    closeDetail();
  });

  /* --------------------------------------------------------- inicio */
  setTab(tabFromHash(), { push: false, scroll: false });
  loadTab("contactos");
  finishBoot();
})();
