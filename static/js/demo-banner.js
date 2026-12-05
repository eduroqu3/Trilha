(function () {
  var app = document.querySelector(".internal-app");
  var banner = document.querySelector("[data-demo-banner]");
  if (!app || !banner) {
    return;
  }

  var GAP = 14;

  function apply() {
    var rect = banner.getBoundingClientRect();
    var height = Math.ceil(rect.bottom + GAP);
    app.style.setProperty("--demo-bar-h", height + "px");
  }

  apply();
  window.addEventListener("resize", apply);
  window.addEventListener("orientationchange", apply);

  if ("ResizeObserver" in window) {
    new ResizeObserver(apply).observe(banner);
  }
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(apply);
  }
})();
