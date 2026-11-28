/* ============================================================================
   TechDev · panel de administración
   Todo se guarda por AJAX; no se pierde el contexto al editar.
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

  const state = { services: [], apps: [], posts: [], contacts: {} };
  const editing = { service: null, app: null, post: null };
  const TABS = ["servicios", "aplicaciones", "blog", "contactos"];

  /* --------------------------------------------------------------- utilidades */
  const toast = document.getElementById("toast");
  let toastTimer = 0;
  const showToast = (message) => {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3000);
  };

  async function request(url, { method = "GET", body } = {}) {
    const options = {
      method,
      credentials: "same-origin",
      headers: { Accept: "application/json" },
    };
    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    const response = await fetch(url, options);
    if (response.status === 401) {
      window.location.href = "/admin/login";
      throw new Error("La sesión caducó.");
    }
    let payload = null;
    try {
      payload = await response.json();
    } catch (error) {
      payload = null;
    }
    if (!response.ok) {
      throw new Error((payload && payload.detail) || "No se pudo completar la operación.");
    }
    return payload || {};
  }

  const field = (form, name) => {
    const input = form.querySelector(`[name="${name}"]`);
    return input || { value: "" };
  };

  const thumbFor = (url, label) => {
    const box = el("div", "admin-thumb");
    if (url) {
      const img = new Image();
      img.src = url;
      img.alt = "";
      img.loading = "lazy";
      box.append(img);
    } else {
      box.textContent = (label || "?").trim().charAt(0).toUpperCase();
    }
    return box;
  };

  const badge = (text, variant = "") => {
    const node = el("span", `badge ${variant}`.trim());
    const dot = el("span", "dot");
    node.append(dot, document.createTextNode(text));
    return node;
  };

  const emptyList = (container, message) => {
    container.innerHTML = "";
    const box = el("div", "empty card");
    const icon = el("span", "empty__icon");
    icon.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h10"/></svg>';
    const text = el("p", "muted");
    text.textContent = message;
    box.append(icon, text);
    container.append(box);
  };

  const findByTitle = (items, id) => items.find((item) => String(item.id) === String(id));

  /* ------------------------------------------------------------- campo imágenes */
  function createImageField(root) {
    let images = [];
    const max = Number(root.dataset.max || 8);
    const grid = $("[data-image-grid]", root);
    const fileInput = $("[data-image-file]", root);
    const urlInput = $("[data-image-url]", root);
    const addButton = $("[data-image-add]", root);
    const note = $("[data-image-note]", root);
    const baseNote = note ? note.textContent : "";

    const render = () => {
      grid.innerHTML = "";
      images.forEach((url, index) => {
        const figure = el(
          "div",
          `image-thumb${index === 0 && images.length > 1 ? " image-thumb--cover" : ""}`
        );
        const img = new Image();
        img.src = url;
        img.alt = "";
        const remove = el("button", "image-thumb__remove");
        remove.type = "button";
        remove.textContent = "✕";
        remove.setAttribute("aria-label", "Quitar imagen");
        remove.addEventListener("click", () => {
          images.splice(index, 1);
          render();
        });
        figure.append(img, remove);
        grid.append(figure);
      });
      if (fileInput) fileInput.disabled = images.length >= max;
      if (addButton) addButton.disabled = images.length >= max;
      if (note) note.textContent = baseNote;
    };

    const progress = $("[data-upload-progress]", root);
    const progressBar = $("[data-upload-bar]", root);
    const progressText = $("[data-upload-text]", root);

    const setProgress = (value) => {
      if (!progress) return;
      if (value === null) {
        progress.hidden = true;
        if (progressBar) progressBar.style.width = "0%";
        if (progressText) progressText.textContent = "0 %";
        return;
      }
      const percent = Math.max(0, Math.min(100, Math.round(value)));
      progress.hidden = false;
      if (progressBar) progressBar.style.width = `${percent}%`;
      if (progressText) progressText.textContent = `${percent} %`;
    };

    const uploadFile = (file) =>
      new Promise((resolve, reject) => {
        const data = new FormData();
        data.append("file", file);
        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/admin/api/upload");
        xhr.withCredentials = true;
        xhr.setRequestHeader("Accept", "application/json");
        xhr.upload.addEventListener("progress", (event) => {
          if (event.lengthComputable) setProgress((event.loaded / event.total) * 100);
        });
        xhr.addEventListener("load", () => {
          let payload = {};
          try {
            payload = JSON.parse(xhr.responseText || "{}");
          } catch (error) {
            payload = {};
          }
          if (xhr.status === 401) {
            window.location.href = "/admin/login";
            reject(new Error("La sesión caducó."));
            return;
          }
          if (xhr.status >= 200 && xhr.status < 300) resolve(payload);
          else reject(new Error(payload.detail || "No se pudo subir la imagen"));
        });
        xhr.addEventListener("error", () => reject(new Error("No se pudo subir la imagen.")));
        xhr.addEventListener("loadend", () => setProgress(null));
        xhr.send(data);
      });

    const upload = async (files) => {
      for (const file of files) {
        if (images.length >= max) {
          showToast(`Puedes añadir hasta ${max} imágenes.`);
          break;
        }
        if (note) note.textContent = "Subiendo imagen…";
        setProgress(0);
        try {
          const payload = await uploadFile(file);
          images.push(payload.url);
          render();
        } catch (error) {
          showToast(error.message || "No se pudo subir la imagen.");
        } finally {
          setProgress(null);
          if (note) note.textContent = baseNote;
        }
      }
    };

    fileInput?.addEventListener("change", () => {
      const files = Array.from(fileInput.files || []);
      fileInput.value = "";
      upload(files);
    });

    addButton?.addEventListener("click", () => {
      const url = (urlInput?.value || "").trim();
      if (!url) return;
      if (images.length >= max) {
        showToast(`Puedes añadir hasta ${max} imágenes.`);
        return;
      }
      if (!/^(https?:\/\/|\/media\/|\/static\/)/.test(url)) {
        showToast("Usa una URL https:// o sube la imagen desde tu equipo.");
        return;
      }
      images.push(url);
      urlInput.value = "";
      render();
    });

    urlInput?.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        addButton?.click();
      }
    });

    render();
    return {
      set(values) {
        images = Array.isArray(values) ? values.slice(0, max) : [];
        render();
      },
      get() {
        return images.slice();
      },
    };
  }

  const imageFields = {
    service: createImageField($('#service-dialog [data-images]')),
    app: createImageField($('#app-dialog [data-images]')),
    post: createImageField($('#post-dialog [data-images]')),
  };

  /* ------------------------------------------------------------------ listas */
  const renderServices = () => {
    const list = $('[data-admin-list="services"]');
    const count = $('[data-count="services"]');
    if (count) count.textContent = String(state.services.length);
    if (!list) return;
    if (!state.services.length) {
      emptyList(list, "No hay servicios todavía. Crea el primero con «Nuevo servicio».");
      return;
    }
    list.innerHTML = "";
    state.services.forEach((service) => {
      const item = el("article", "admin-item");
      const body = el("div", "admin-item__body");
      const title = el("h3", "admin-item__title");
      title.textContent = service.title;
      const text = el("p", "admin-item__text");
      text.textContent = service.description || "Sin descripción.";
      const meta = el("div", "admin-meta");
      meta.append(badge(service.visible ? "Visible" : "Oculto", service.visible ? "badge-ok" : "badge-muted"));
      if (service.image_url) meta.append(badge("Con imagen"));
      if (service.link_url) meta.append(badge("Con enlace"));
      meta.append(document.createTextNode(`Orden ${service.sort_order}`));
      body.append(title, text, meta);

      const actions = el("div", "admin-item__actions");
      const edit = el("button", "btn btn-ghost btn-sm");
      edit.type = "button";
      edit.textContent = "Editar";
      edit.dataset.editService = String(service.id);
      const remove = el("button", "btn btn-danger btn-sm");
      remove.type = "button";
      remove.textContent = "Eliminar";
      remove.dataset.deleteService = String(service.id);
      actions.append(edit, remove);

      item.append(thumbFor(service.image_url, service.title), body, actions);
      list.append(item);
    });
  };

  const renderApps = () => {
    const list = $('[data-admin-list="apps"]');
    const count = $('[data-count="apps"]');
    if (count) count.textContent = String(state.apps.length);
    if (!list) return;
    if (!state.apps.length) {
      emptyList(list, "No hay aplicaciones publicadas. Crea la primera con «Nueva aplicación».");
      return;
    }
    list.innerHTML = "";
    state.apps.forEach((app) => {
      const item = el("article", "admin-item");
      const body = el("div", "admin-item__body");
      const title = el("h3", "admin-item__title");
      title.textContent = app.title;
      const text = el("p", "admin-item__text");
      text.textContent = app.excerpt || app.description || "Sin descripción.";
      const meta = el("div", "admin-meta");
      if (app.tag) meta.append(badge(app.tag));
      const priceVariant =
        app.price_state === "free"
          ? "badge-ok"
          : app.price_state === "soldout"
          ? "badge-muted"
          : "badge-warn";
      meta.append(badge(app.price_display || "RESERVADO", priceVariant));
      meta.append(badge(app.visible ? "Visible" : "Oculto", app.visible ? "badge-ok" : "badge-muted"));
      meta.append(document.createTextNode(`${app.images.length} imagen${app.images.length === 1 ? "" : "es"}`));
      body.append(title, text, meta);

      const actions = el("div", "admin-item__actions");
      const edit = el("button", "btn btn-ghost btn-sm");
      edit.type = "button";
      edit.textContent = "Editar";
      edit.dataset.editApp = String(app.id);
      const remove = el("button", "btn btn-danger btn-sm");
      remove.type = "button";
      remove.textContent = "Eliminar";
      remove.dataset.deleteApp = String(app.id);
      actions.append(edit, remove);

      item.append(thumbFor(app.images[0], app.title), body, actions);
      list.append(item);
    });
  };

  const renderPosts = () => {
    const list = $('[data-admin-list="posts"]');
    const count = $('[data-count="posts"]');
    if (count) count.textContent = String(state.posts.length);
    if (!list) return;
    if (!state.posts.length) {
      emptyList(list, "El blog está vacío. Crea la primera publicación con «Nueva publicación».");
      return;
    }
    list.innerHTML = "";
    state.posts.forEach((post) => {
      const item = el("article", "admin-item");
      const body = el("div", "admin-item__body");
      const title = el("h3", "admin-item__title");
      title.textContent = post.title;
      const text = el("p", "admin-item__text");
      text.textContent = post.excerpt || "Sin contenido.";
      const meta = el("div", "admin-meta");
      if (post.tag) meta.append(badge(post.tag));
      meta.append(badge(post.visible ? "Visible" : "Oculto", post.visible ? "badge-ok" : "badge-muted"));
      meta.append(badge("Markdown"));
      meta.append(document.createTextNode(`${post.images.length} imagen${post.images.length === 1 ? "" : "es"}`));
      body.append(title, text, meta);

      const actions = el("div", "admin-item__actions");
      const edit = el("button", "btn btn-ghost btn-sm");
      edit.type = "button";
      edit.textContent = "Editar";
      edit.dataset.editPost = String(post.id);
      const remove = el("button", "btn btn-danger btn-sm");
      remove.type = "button";
      remove.textContent = "Eliminar";
      remove.dataset.deletePost = String(post.id);
      actions.append(edit, remove);

      item.append(thumbFor(post.images[0], post.title), body, actions);
      list.append(item);
    });
  };

  let contactsReady = false;
  const renderContacts = (force = false) => {
    if (contactsReady && !force) return;
    const form = $("[data-contact-form]");
    if (!form) return;
    Object.entries(state.contacts || {}).forEach(([key, value]) => {
      const input = form.querySelector(`[name="${key}"]`);
      if (input) input.value = value;
    });
    contactsReady = true;
  };

  const renderAll = () => {
    renderServices();
    renderApps();
    renderPosts();
    renderContacts();
  };

  /* ------------------------------------------------------------- pestañas */
  function setTab(tab) {
    if (!TABS.includes(tab)) tab = "servicios";
    $$("[data-admin-panel]").forEach((panel) => {
      panel.hidden = panel.dataset.adminPanel !== tab;
    });
    $$("[data-admin-tab]").forEach((button) => {
      const active = button.dataset.adminTab === tab;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
    });
    window.history.replaceState(null, "", `#${tab}`);
  }

  /* -------------------------------------------------------------- diálogos */
  const dialogs = {
    service: document.getElementById("service-dialog"),
    app: document.getElementById("app-dialog"),
    post: document.getElementById("post-dialog"),
  };
  const forms = {
    service: $('[data-form="service"]'),
    app: $('[data-form="app"]'),
    post: $('[data-form="post"]'),
  };

  function setImages(type, values) {
    imageFields[type].set(values);
  }

  function openDialog(type, id = null) {
    const dialog = dialogs[type];
    const form = forms[type];
    if (!dialog || !form) return;
    form.reset();
    editing[type] = id;
    const item =
      type === "service"
        ? findByTitle(state.services, id)
        : type === "app"
        ? findByTitle(state.apps, id)
        : findByTitle(state.posts, id);

    const titleNode = $("[data-dialog-title]", dialog);
    if (titleNode) titleNode.textContent = item ? `Editar ${type === "post" ? "publicación" : type === "app" ? "aplicación" : "servicio"}` : `Nuevo ${type === "post" ? "publicación" : type === "app" ? "aplicación" : "servicio"}`;
    const deleteButton = $("[data-dialog-delete]", dialog);
    if (deleteButton) deleteButton.hidden = !item;

    if (type === "service") {
      field(form, "title").value = item?.title || "";
      field(form, "description").value = item?.description || "";
      field(form, "link_url").value = item?.link_url || "";
      field(form, "link_label").value = item?.link_label || "";
      field(form, "sort_order").value = item?.sort_order ?? 0;
      field(form, "visible").checked = item ? Boolean(item.visible) : true;
      setImages("service", item?.image_url ? [item.image_url] : []);
    } else if (type === "app") {
      field(form, "tag").value = item?.tag || "";
      field(form, "title").value = item?.title || "";
      field(form, "description").value = item?.description || "";
      field(form, "price").value = item?.price || "";
      field(form, "contact_url").value = item?.contact_url || "";
      field(form, "sort_order").value = item?.sort_order ?? 0;
      field(form, "visible").checked = item ? Boolean(item.visible) : true;
      setImages("app", item?.images || []);
    } else {
      field(form, "tag").value = item?.tag || "";
      field(form, "title").value = item?.title || "";
      field(form, "markdown").value = item?.markdown || "";
      field(form, "sort_order").value = item?.sort_order ?? 0;
      field(form, "visible").checked = item ? Boolean(item.visible) : true;
      setImages("post", item?.images || []);
    }

    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    window.setTimeout(() => field(form, "title").focus?.(), 60);
  }

  function closeDialog(type) {
    const dialog = dialogs[type];
    if (!dialog) return;
    if (typeof dialog.close === "function") dialog.close();
    else dialog.removeAttribute("open");
    editing[type] = null;
  }

  function payloadFor(type) {
    const form = forms[type];
    const visible = Boolean(field(form, "visible").checked);
    const sortOrder = Number.parseInt(field(form, "sort_order").value, 10) || 0;
    if (type === "service") {
      return {
        title: field(form, "title").value,
        description: field(form, "description").value,
        image_url: imageFields.service.get()[0] || "",
        link_url: field(form, "link_url").value,
        link_label: field(form, "link_label").value,
        sort_order: sortOrder,
        visible,
      };
    }
    if (type === "app") {
      return {
        tag: field(form, "tag").value,
        title: field(form, "title").value,
        description: field(form, "description").value,
        price: field(form, "price").value,
        contact_url: field(form, "contact_url").value,
        sort_order: sortOrder,
        visible,
        images: imageFields.app.get(),
      };
    }
    return {
      tag: field(form, "tag").value,
      title: field(form, "title").value,
      markdown: field(form, "markdown").value,
      sort_order: sortOrder,
      visible,
      images: imageFields.post.get(),
    };
  }

  const BASE_URLS = {
    service: "/admin/api/services",
    app: "/admin/api/apps",
    post: "/admin/api/posts",
  };

  async function save(type, event) {
    event.preventDefault();
    const form = forms[type];
    if (!form.reportValidity()) return;
    const id = editing[type];
    const payload = payloadFor(type);
    if (!payload.title.trim()) {
      showToast("El título es obligatorio.");
      field(form, "title").focus();
      return;
    }
    const url = id ? `${BASE_URLS[type]}/${id}` : BASE_URLS[type];
    try {
      await request(url, { method: id ? "PUT" : "POST", body: payload });
      showToast(id ? "Cambios guardados." : "Contenido publicado.");
      closeDialog(type);
      await loadData();
    } catch (error) {
      showToast(error.message);
    }
  }

  async function removeItem(type, id) {
    const collection =
      type === "service" ? state.services : type === "app" ? state.apps : state.posts;
    const item = findByTitle(collection, id);
    const label = item ? `«${item.title}»` : "este contenido";
    if (!window.confirm(`¿Eliminar ${label}? Esta acción no se puede deshacer.`)) return;
    try {
      await request(`${BASE_URLS[type]}/${id}`, { method: "DELETE" });
      showToast("Contenido eliminado.");
      closeDialog(type);
      await loadData();
    } catch (error) {
      showToast(error.message);
    }
  }

  /* ------------------------------------------------------------------ carga */
  async function loadData() {
    try {
      const data = await request("/admin/api/data");
      state.services = data.services || [];
      state.apps = data.apps || [];
      state.posts = data.posts || [];
      state.contacts = data.contacts || {};
      renderAll();
    } catch (error) {
      showToast(error.message);
      ["services", "apps", "posts"].forEach((name) => {
        const list = $(`[data-admin-list="${name}"]`);
        if (list) emptyList(list, "No se pudo cargar el contenido. Recarga la página.");
      });
    }
  }

  /* --------------------------------------------------------------- eventos */
  document.addEventListener("click", (event) => {
    const newButton = event.target.closest("[data-new]");
    if (newButton) {
      openDialog(newButton.dataset.new);
      return;
    }

    const editButton = event.target.closest("[data-edit-service], [data-edit-app], [data-edit-post]");
    if (editButton) {
      if (editButton.dataset.editService) openDialog("service", editButton.dataset.editService);
      else if (editButton.dataset.editApp) openDialog("app", editButton.dataset.editApp);
      else openDialog("post", editButton.dataset.editPost);
      return;
    }

    const deleteButton = event.target.closest("[data-delete-service], [data-delete-app], [data-delete-post]");
    if (deleteButton) {
      if (deleteButton.dataset.deleteService) removeItem("service", deleteButton.dataset.deleteService);
      else if (deleteButton.dataset.deleteApp) removeItem("app", deleteButton.dataset.deleteApp);
      else removeItem("post", deleteButton.dataset.deletePost);
      return;
    }

    const closeButton = event.target.closest("[data-dialog-close]");
    if (closeButton) {
      const dialog = closeButton.closest("dialog");
      if (dialog && typeof dialog.close === "function") dialog.close();
      else dialog?.removeAttribute("open");
      return;
    }

    const dialogDelete = event.target.closest("[data-dialog-delete]");
    if (dialogDelete) {
      const dialog = dialogDelete.closest("dialog");
      const type = dialog?.id.replace("-dialog", "");
      if (type && editing[type]) removeItem(type, editing[type]);
      return;
    }

    const tabButton = event.target.closest("[data-admin-tab]");
    if (tabButton) {
      setTab(tabButton.dataset.adminTab);
    }
  });

  Object.entries(forms).forEach(([type, form]) => {
    form?.addEventListener("submit", (event) => save(type, event));
  });

  Object.entries(dialogs).forEach(([type, dialog]) => {
    dialog?.addEventListener("click", (event) => {
      if (event.target === dialog) closeDialog(type);
    });
  });

  $("[data-contact-form]")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const payload = {
      phone: field(form, "phone").value,
      email: field(form, "email").value,
      whatsapp: field(form, "whatsapp").value,
      telegram: field(form, "telegram").value,
    };
    if (payload.email && !payload.email.includes("@")) {
      showToast("El correo no es válido.");
      field(form, "email").focus();
      return;
    }
    try {
      const data = await request("/admin/api/contacts", { method: "PUT", body: payload });
      state.contacts = data.contacts || payload;
      renderContacts(true);
      showToast("Contactos actualizados.");
    } catch (error) {
      showToast(error.message);
    }
  });

  /* ------------------------------------------------------- estrellas y arranque */
  const starfield = $("[data-starfield]");
  if (starfield) {
    let seed = 20261128;
    const random = () => {
      seed = (seed * 1103515245 + 12345) % 2147483648;
      return seed / 2147483648;
    };
    const fragment = document.createDocumentFragment();
    for (let i = 0; i < 64; i += 1) {
      const star = el("span", "star");
      star.style.setProperty("--x", `${(random() * 99).toFixed(2)}%`);
      star.style.setProperty("--y", `${(2 + random() * 92).toFixed(2)}%`);
      star.style.setProperty("--r", `${(0.7 + random() * 0.5).toFixed(2)}px`);
      star.style.setProperty("--dur", `${(7 + random() * 8).toFixed(1)}s`);
      star.style.setProperty("--delay", `${(-random() * 10).toFixed(1)}s`);
      fragment.appendChild(star);
    }
    starfield.appendChild(fragment);
  }

  setTab((window.location.hash || "").replace("#", ""));
  loadData();
})();
