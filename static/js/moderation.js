(() => {
  const panel = document.querySelector("[data-moderation-panel]");
  if (!panel) return;

  const showToast = (message) => {
    const stack = document.querySelector("[data-toast-stack]");
    if (!stack || !message) return;
    const toast = document.createElement("div");
    toast.className = "toast toast-success";
    toast.setAttribute("role", "status");
    toast.dataset.toast = "";
    const copy = document.createElement("p");
    copy.className = "toast-text";
    copy.textContent = message;
    toast.appendChild(copy);
    stack.appendChild(toast);
    window.setTimeout(() => toast.remove(), 7000);
  };

  const updateBadge = () => {
    document.querySelectorAll("[data-pending-count]").forEach((badge) => {
      const value = Number.parseInt(badge.textContent, 10) || 0;
      badge.textContent = String(Math.max(0, value - 1));
    });
  };

  const load = async (url) => {
    panel.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
      if (!response.ok) throw new Error("Falha ao carregar a fila");
      panel.innerHTML = await response.text();
      bind();
      window.history.replaceState({}, "", url);
      panel.focus({ preventScroll: true });
    } catch (error) {
      window.location.href = url;
    } finally {
      panel.removeAttribute("aria-busy");
    }
  };

  const reloadPanel = () => load(window.location.href);

  const moderate = async (form) => {
    const button = form.querySelector("button");
    if (button) button.disabled = true;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: new FormData(form),
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Falha ao moderar");
      const data = await response.json();
      showToast(data.message);
      updateBadge();
      const card = form.closest("[data-comment-card]");
      if (card) card.remove();
      if (!panel.querySelector("[data-comment-card]")) reloadPanel();
      else {
        const summary = panel.querySelector("[data-moderation-summary]");
        if (summary && typeof data.remaining === "number") {
          summary.textContent = summary.textContent.replace(/^\d+/, String(data.remaining));
        }
      }
    } catch (error) {
      form.submit();
    } finally {
      if (button) button.disabled = false;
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

  bind();
})();
