(() => {
  const AUTO_DISMISS_MS = 7000;

  const dismiss = (toast) => {
    if (!toast || toast.classList.contains("is-leaving")) return;
    toast.classList.add("is-leaving");
    toast.addEventListener("animationend", () => toast.remove(), { once: true });
    window.setTimeout(() => toast.remove(), 400);
  };

  document.querySelectorAll("[data-toast]").forEach((toast) => {
    const close = toast.querySelector("[data-toast-close]");
    if (close) close.addEventListener("click", () => dismiss(toast));
    window.setTimeout(() => dismiss(toast), AUTO_DISMISS_MS);
  });
})();
