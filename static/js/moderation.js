(() => {
  const panel = document.querySelector("[data-moderation-panel]");
  if (!panel) return;

  const toast = (message, level = "success") => {
    if (window.trilhaToast) {
      window.trilhaToast(message, level);
      return;
    }
    const stack = document.querySelector("[data-toast-stack]");
    if (!stack || !message) return;
    const item = document.createElement("div");
    item.className = `toast toast-${level}`;
    item.setAttribute("role", "status");
    item.textContent = message;
    stack.appendChild(item);
    window.setTimeout(() => item.remove(), 7000);
  };

  const setBusy = (busy) => {
    if (busy) panel.setAttribute("aria-busy", "true");
    else panel.removeAttribute("aria-busy");
  };

  const render = (html, url) => {
    panel.innerHTML = html;
    if (url) window.history.replaceState({}, "", url);
    bind();
  };

  const load = async (url) => {
    setBusy(true);
    try {
      const response = await fetch(url, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Falha ao carregar a fila");
      render(await response.text(), url);
    } catch (error) {
      window.location.href = url;
      return;
    } finally {
      setBusy(false);
    }
    panel.focus({ preventScroll: true });
  };

  const moderate = async (form) => {
    const card = form.closest("[data-comment-card]");
    const buttons = card ? card.querySelectorAll("button") : [];
    buttons.forEach((button) => {
      button.disabled = true;
    });
    if (card) card.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: new FormData(form),
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Falha ao moderar");
      const data = await response.json();
      toast(data.message, data.level || "success");
      render(data.html, data.url);
      panel.focus({ preventScroll: true });
    } catch (error) {
      toast("Não foi possível concluir a moderação. Tente novamente.", "error");
      buttons.forEach((button) => {
        button.disabled = false;
      });
      if (card) card.removeAttribute("aria-busy");
    }
  };

  function bind() {
    panel.querySelectorAll("form[data-moderation-form]").forEach((form) => {
      if (form.dataset.bound === "1") return;
      form.dataset.bound = "1";
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        moderate(form);
      });
    });
    panel.querySelectorAll("[data-moderation-page]").forEach((link) => {
      if (link.dataset.bound === "1") return;
      link.dataset.bound = "1";
      link.addEventListener("click", (event) => {
        event.preventDefault();
        load(link.href);
      });
    });
  }

  const filter = document.querySelector("[data-moderation-filter]");
  if (filter) {
    const filterUrl = () => {
      const url = new URL(window.location.href);
      if (filter.value) url.searchParams.set("ciclo", filter.value);
      else url.searchParams.delete("ciclo");
      url.searchParams.delete("pagina");
      return url.toString();
    };
    filter.addEventListener("change", () => load(filterUrl()));
    filter.closest("form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      load(filterUrl());
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const tag = (event.target.tagName || "").toLowerCase();
    if (["input", "textarea", "select"].includes(tag) || event.target.isContentEditable) return;
    const key = event.key.toLowerCase();
    if (key !== "a" && key !== "o") return;
    const form = panel.querySelector(`form[data-status="${key === "a" ? "approved" : "hidden"}"]`);
    if (!form) return;
    event.preventDefault();
    moderate(form);
  });

  bind();
})();
