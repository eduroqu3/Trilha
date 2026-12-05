(function () {
  var app = document.querySelector(".internal-app");
  var banner = document.querySelector("[data-demo-banner]");
  var main = document.querySelector(".internal-main");
  var sidebar = document.querySelector(".internal-sidebar");
  if (!app || !banner || !main || !sidebar) {
    return;
  }

  var GAP = 14;

  function apply() {
    var rect = banner.getBoundingClientRect();
    var mainRect = main.getBoundingClientRect();
    var sidebarRect = sidebar.getBoundingClientRect();
    var height = Math.ceil(rect.bottom + GAP);
    app.style.setProperty("--demo-bar-h", height + "px");
    var hasSidebar = sidebarRect.width > 0;
    var bannerLeft = hasSidebar ? Math.min(mainRect.left, sidebarRect.left) : mainRect.left;
    var bannerRight = hasSidebar ? Math.max(mainRect.right, sidebarRect.right) : mainRect.right;
    app.style.setProperty("--demo-banner-left", Math.round(bannerLeft) + "px");
    app.style.setProperty("--demo-banner-width", Math.round(bannerRight - bannerLeft) + "px");
  }

  apply();
  window.addEventListener("resize", apply);
  window.addEventListener("orientationchange", apply);

  if ("ResizeObserver" in window) {
    var observer = new ResizeObserver(apply);
    observer.observe(banner);
    observer.observe(main);
    observer.observe(sidebar);
  }
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(apply);
  }
})();
