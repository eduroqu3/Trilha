(function () {
  var directory = document.querySelector("[data-demo-directory]");
  if (!directory) return;

  var search = directory.querySelector("[data-demo-search]");
  var sort = directory.querySelector("[data-demo-sort]");
  var accounts = Array.prototype.slice.call(directory.querySelectorAll("[data-demo-account]"));
  var list = directory.querySelector("[data-demo-list]");
  var filters = Array.prototype.slice.call(directory.querySelectorAll("[data-demo-filter]"));
  var resultCount = directory.querySelector("[data-demo-results]");
  var emptyState = directory.querySelector("[data-demo-empty]");
  var pagination = directory.querySelector("[data-demo-pagination]");
  var previous = directory.querySelector("[data-demo-previous]");
  var next = directory.querySelector("[data-demo-next]");
  var pageStatus = directory.querySelector("[data-demo-page-status]");
  var pageSize = Math.max(1, Number.parseInt(list && list.dataset.pageSize, 10) || accounts.length || 1);
  var canPaginate = Boolean(list && pagination && accounts.length);
  var activeRole = "all";
  var currentPage = 0;
  var matchingAccounts = accounts.slice();
  var collator = new Intl.Collator("pt-BR", { sensitivity: "base", numeric: true });

  function normalize(value) {
    return (value || "")
      .toLocaleLowerCase("pt-BR")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function applyFilters(resetPage) {
    if (resetPage) currentPage = 0;
    var query = normalize(search ? search.value.trim() : "");
    matchingAccounts = accounts.filter(function (account) {
      var roleMatches = activeRole === "all" || account.dataset.role === activeRole;
      var textMatches = !query || normalize(account.textContent).indexOf(query) !== -1;
      return roleMatches && textMatches;
    });

    if (sort && canPaginate) {
      var direction = sort.value === "desc" ? -1 : 1;
      matchingAccounts.sort(function (left, right) {
        return collator.compare(
          left.dataset.sortValue || left.textContent,
          right.dataset.sortValue || right.textContent
        ) * direction;
      });
    }

    var total = matchingAccounts.length;
    var pageCount = Math.ceil(total / pageSize);
    currentPage = pageCount ? Math.min(currentPage, pageCount - 1) : 0;
    var start = canPaginate ? currentPage * pageSize : 0;
    var visibleAccounts = canPaginate
      ? matchingAccounts.slice(start, start + pageSize)
      : matchingAccounts;

    accounts.forEach(function (account) { account.hidden = true; });
    if (canPaginate) {
      visibleAccounts.forEach(function (account) {
        account.hidden = false;
        list.appendChild(account);
      });
    } else {
      visibleAccounts.forEach(function (account) { account.hidden = false; });
    }

    if (resultCount) {
      if (canPaginate && total) {
        var first = start + 1;
        var last = Math.min(start + pageSize, total);
        resultCount.textContent = "Exibindo " + first + "–" + last + " de " + total + " contas.";
      } else {
        resultCount.textContent = "Exibindo " + total + " de " + accounts.length + " contas.";
      }
    }
    if (emptyState) emptyState.hidden = total > 0;
    if (pagination && canPaginate) {
      pagination.hidden = total <= pageSize;
      if (pageStatus) {
        pageStatus.textContent = total
          ? "Página " + (currentPage + 1) + " de " + pageCount
          : "Nenhuma conta encontrada.";
      }
      if (previous) previous.disabled = currentPage === 0;
      if (next) next.disabled = !pageCount || currentPage >= pageCount - 1;
    }
  }

  filters.forEach(function (button) {
    button.addEventListener("click", function () {
      activeRole = button.dataset.demoFilter || "all";
      filters.forEach(function (filter) {
        var active = filter === button;
        filter.classList.toggle("is-active", active);
        filter.setAttribute("aria-pressed", active ? "true" : "false");
      });
      applyFilters(true);
    });
  });

  if (search) search.addEventListener("input", function () { applyFilters(true); });
  if (sort) sort.addEventListener("change", function () { applyFilters(true); });
  if (previous) previous.addEventListener("click", function () {
    if (currentPage > 0) { currentPage -= 1; applyFilters(false); }
  });
  if (next) next.addEventListener("click", function () {
    if (currentPage + 1 < Math.ceil(matchingAccounts.length / pageSize)) {
      currentPage += 1;
      applyFilters(false);
    }
  });

  applyFilters(true);
})();
