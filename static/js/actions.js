(() => {
  const toast = (message, level = "success") => {
    if (window.trilhaToast) window.trilhaToast(message, level);
  };

  const csrfToken = (form) => form.querySelector('input[name="csrfmiddlewaretoken"]')?.value || "";

  const countBadge = (key) => (key ? document.querySelector(`[data-count="${key}"]`) : null);

  const updateCount = (key, total) => {
    const badge = countBadge(key);
    if (badge && typeof total === "number") badge.textContent = total;
  };

  const patchRead = (form, data) => {
    const row = form.closest("[data-ajax-item]");
    row?.classList.remove("is-new");
    row?.querySelector("[data-new-badge]")?.remove();
    form.remove();
    const counter = document.querySelector("[data-unread-badge]");
    if (counter && typeof data.unread === "number") {
      counter.textContent = `${data.unread} ${data.unread === 1 ? "novo" : "novos"}`;
      counter.hidden = data.unread === 0;
    }
  };

  const patchToggle = (form, data) => {
    const row = form.closest("[data-ajax-item]");
    const pill = row?.querySelector("[data-status-pill]");
    if (pill) pill.hidden = Boolean(data.active);
    const button = form.querySelector("button[type='submit']");
    if (button) {
      button.textContent = data.active ? "Desativar" : "Reativar";
      button.classList.toggle("danger-button", Boolean(data.active));
    }
    updateCount(form.dataset.countKey, data.count);
    const inactiveLink = document.querySelector("[data-inactive-link]");
    if (inactiveLink && typeof data.inactive_count === "number") {
      inactiveLink.hidden = data.inactive_count === 0;
      inactiveLink.textContent = `Mostrar inativos (${data.inactive_count})`;
    }
    if (!data.active && !data.include_inactive) row?.remove();
  };

  const patchUser = (form, data) => {
    const row = form.closest("[data-ajax-item]");
    const badge = row?.querySelector("[data-status-badge]");
    if (badge) {
      badge.textContent = data.status_label;
      badge.classList.toggle("is-active", Boolean(data.active));
      badge.classList.toggle("is-inactive", !data.active);
    }
    const button = form.querySelector("button[type='submit']");
    if (button) {
      button.textContent = data.active ? "Desativar" : "Reativar";
      button.classList.toggle("danger-button", Boolean(data.active));
    }
    const credential = row?.querySelector("[data-credential-link]");
    if (credential) {
      credential.hidden = !data.active;
    } else if (data.active && data.credential_url && row) {
      const link = document.createElement("a");
      link.className = "text-button";
      link.href = data.credential_url;
      link.dataset.credentialLink = "";
      link.textContent = "Gerar credencial";
      row.querySelector(".row-actions")?.insertBefore(link, form);
    }
  };

  const removeRow = (form, data) => {
    form.closest("[data-ajax-item]")?.remove();
    updateCount(form.dataset.countKey, data.count);
  };

  document.addEventListener("submit", async (event) => {
    const form = event.target.closest("form[data-ajax-action]");
    if (!form || event.defaultPrevented || form.dataset.ajaxBusy === "1") return;
    event.preventDefault();
    form.dataset.ajaxBusy = "1";
    form.setAttribute("aria-busy", "true");
    try {
      const response = await fetch(form.getAttribute("action") || window.location.href, {
        method: "POST",
        headers: {
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": csrfToken(form),
        },
        body: new FormData(form),
        credentials: "same-origin",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.ok) {
        throw new Error(data.message || "Não foi possível concluir a ação. Tente novamente.");
      }
      toast(data.message);
      switch (form.dataset.ajaxAction) {
        case "read":
          patchRead(form, data);
          break;
        case "toggle":
          patchToggle(form, data);
          break;
        case "toggle-user":
          patchUser(form, data);
          break;
        default:
          removeRow(form, data);
          break;
      }
    } catch (error) {
      toast(error.message || "Não foi possível concluir a ação. Tente novamente.", "error");
    } finally {
      form.dataset.ajaxBusy = "";
      form.removeAttribute("aria-busy");
    }
  });
})();
