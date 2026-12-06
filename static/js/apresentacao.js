(() => {
  document.querySelectorAll("[data-auto-submit] select").forEach((select) => {
    select.addEventListener("change", () => select.form?.requestSubmit());
  });

  const openButton = document.querySelector("[data-qr-open]");
  const dialog = document.querySelector("[data-qr-dialog]");
  if (!openButton || !dialog || typeof dialog.showModal !== "function") return;

  const closeButton = dialog.querySelector("[data-qr-close]");
  openButton.addEventListener("click", () => {
    dialog.showModal();
    closeButton?.focus();
  });
  closeButton?.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
})();
