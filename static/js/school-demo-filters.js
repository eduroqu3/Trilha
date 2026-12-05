(function () {
  var directory = document.querySelector("[data-demo-directory]");
  if (!directory) return;

  var search = directory.querySelector("[data-demo-search]");
  var accounts = Array.prototype.slice.call(directory.querySelectorAll("[data-demo-account]"));
  var filters = Array.prototype.slice.call(directory.querySelectorAll("[data-demo-filter]"));
  var resultCount = directory.querySelector("[data-demo-results]");
  var emptyState = directory.querySelector("[data-demo-empty]");
  var activeRole = "all";

  function normalize(value) {
    return (value || "")
      .toLocaleLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function applyFilters() {
    var query = normalize(search ? search.value.trim() : "");
    var visible = 0;

    accounts.forEach(function (account) {
      var roleMatches = activeRole === "all" || account.dataset.role === activeRole;
      var textMatches = !query || normalize(account.textContent).indexOf(query) !== -1;
      var matches = roleMatches && textMatches;
      account.hidden = !matches;
      if (matches) visible += 1;
    });

    if (resultCount) {
      resultCount.textContent = "Exibindo " + visible + " de " + accounts.length + " contas.";
    }
    if (emptyState) emptyState.hidden = visible > 0;
  }

  filters.forEach(function (button) {
    button.addEventListener("click", function () {
      activeRole = button.dataset.demoFilter || "all";
      filters.forEach(function (filter) {
        var active = filter === button;
        filter.classList.toggle("is-active", active);
        filter.setAttribute("aria-pressed", active ? "true" : "false");
      });
      applyFilters();
    });
  });

  if (search) search.addEventListener("input", applyFilters);
  applyFilters();
})();
