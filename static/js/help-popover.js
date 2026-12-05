(() => {
  document.querySelectorAll("[data-help-popover]").forEach((popover) => {
    const summary = popover.querySelector("summary");
    if (!summary) return;
    let closeTimer;

    const open = () => {
      window.clearTimeout(closeTimer);
      popover.open = true;
    };
    const closeSoon = () => {
      closeTimer = window.setTimeout(() => {
        if (!popover.contains(document.activeElement)) popover.open = false;
      }, 140);
    };

    popover.addEventListener("pointerenter", open);
    popover.addEventListener("pointerleave", closeSoon);
    popover.addEventListener("focusin", open);
    summary.addEventListener("click", (event) => {
      event.preventDefault();
      open();
    });
    popover.addEventListener("focusout", (event) => {
      if (!popover.contains(event.relatedTarget)) closeSoon();
    });
    popover.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        popover.open = false;
        summary.focus();
      }
    });
    document.addEventListener("click", (event) => {
      if (!popover.contains(event.target)) popover.open = false;
    });
  });
})();
