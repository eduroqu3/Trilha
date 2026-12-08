(() => {
  const AUTO_DISMISS_MS = 7000;
  const ICONS = {
    success: '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    error: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.5"/>',
    danger: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.5"/>',
    warning: '<path d="M12 3 2.5 20h19L12 3Z"/><path d="M12 9v5M12 17.2v.3"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
  };

  const dismiss = (toast) => {
    if (!toast || toast.classList.contains("is-leaving")) return;
    toast.classList.add("is-leaving");
    toast.addEventListener("animationend", () => toast.remove(), { once: true });
    window.setTimeout(() => toast.remove(), 400);
  };

  const ensureStack = () => {
    let stack = document.querySelector("[data-toast-stack]");
    if (stack) return stack;
    stack = document.createElement("div");
    stack.className = "toast-stack";
    stack.dataset.toastStack = "";
    stack.setAttribute("aria-live", "polite");
    document.body.appendChild(stack);
    return stack;
  };

  const show = (message, level = "success") => {
    if (!message) return null;
    const stack = ensureStack();
    const toast = document.createElement("div");
    toast.className = `toast toast-${ICONS[level] ? level : "info"}`;
    toast.setAttribute("role", level === "error" || level === "danger" ? "alert" : "status");
    toast.dataset.toast = "";

    const icon = document.createElement("span");
    icon.className = "toast-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${ICONS[level] || ICONS.info}</svg>`;

    const copy = document.createElement("p");
    copy.className = "toast-text";
    copy.textContent = message;

    const close = document.createElement("button");
    close.type = "button";
    close.className = "toast-close";
    close.dataset.toastClose = "";
    close.setAttribute("aria-label", "Fechar aviso");
    close.innerHTML = '<span aria-hidden="true">×</span>';

    toast.append(icon, copy, close);
    stack.appendChild(toast);
    window.setTimeout(() => dismiss(toast), AUTO_DISMISS_MS);
    return toast;
  };

  document.addEventListener("click", (event) => {
    const close = event.target.closest("[data-toast-close]");
    if (!close) return;
    dismiss(close.closest("[data-toast]"));
  });

  document.querySelectorAll("[data-toast]").forEach((toast) => {
    window.setTimeout(() => dismiss(toast), AUTO_DISMISS_MS);
  });

  window.trilhaToast = show;
})();
