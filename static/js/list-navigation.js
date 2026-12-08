(() => {
  const normalize = (value) => (value || "")
    .toLocaleLowerCase("pt-BR")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();

  const makeEmptyMessage = (list) => {
    const tag = ["UL", "OL"].includes(list.tagName) ? "LI" : list.tagName === "TBODY" ? "TR" : "DIV";
    const empty = document.createElement(tag);
    empty.className = "empty-state list-navigation-empty structure-pagination-empty";
    empty.hidden = true;
    empty.setAttribute("role", "status");
    empty.textContent = list.dataset.emptyText || "Nenhum item corresponde à pesquisa.";
    if (tag === "TR") {
      const cell = document.createElement("td");
      cell.className = "empty-cell";
      cell.colSpan = list.closest("table")?.querySelectorAll("thead th").length || 1;
      cell.textContent = empty.textContent;
      empty.textContent = "";
      empty.appendChild(cell);
    }
    return empty;
  };

  const setupList = (root) => {
    const scope = root.closest("[data-list-scope]") || root.parentElement || root;
    const list = root.querySelector("[data-paginated-list]") || scope.querySelector("[data-paginated-list]");
    const search = root.querySelector("[data-list-search]");
    const sort = root.querySelector("[data-list-sort]");
    const pagination = root.querySelector("[data-list-pagination]") || scope.querySelector("[data-list-pagination]");
    if (!list || !pagination) return;

    const items = Array.from(list.children).filter((item) => item.matches("[data-list-item]"));
    if (!items.length) return;

    const pageSize = Math.max(1, Number.parseInt(list.dataset.pageSize || "6", 10) || 6);
    const itemLabel = list.dataset.itemLabel || "itens";
    const itemLabelOne = list.dataset.itemLabelOne || "item";
    const previous = pagination.querySelector("[data-page-previous]");
    const next = pagination.querySelector("[data-page-next]");
    const status = pagination.querySelector("[data-page-status]");
    const empty = makeEmptyMessage(list);
    list.appendChild(empty);

    let currentPage = 0;
    let matchingItems = [...items];

    const update = () => {
      const query = normalize(search?.value || "");
      matchingItems = items.filter((item) => item.isConnected && (!query || normalize(item.dataset.filterValue || item.textContent).includes(query)));
      const direction = sort?.value === "desc" ? -1 : 1;
      matchingItems.sort((a, b) => {
        const valueA = normalize(a.dataset.sortValue || a.dataset.filterValue || a.textContent);
        const valueB = normalize(b.dataset.sortValue || b.dataset.filterValue || b.textContent);
        return valueA.localeCompare(valueB, "pt-BR", { sensitivity: "base", numeric: true }) * direction;
      });

      const pageCount = Math.ceil(matchingItems.length / pageSize);
      currentPage = pageCount ? Math.min(currentPage, pageCount - 1) : 0;
      const firstIndex = currentPage * pageSize;
      const visibleItems = new Set(matchingItems.slice(firstIndex, firstIndex + pageSize));
      items.forEach((item) => { item.hidden = !visibleItems.has(item); });
      matchingItems.forEach((item) => list.insertBefore(item, empty));

      empty.hidden = matchingItems.length > 0;
      pagination.hidden = matchingItems.length <= pageSize;
      if (status) {
        const total = matchingItems.length;
        status.textContent = total
          ? `Página ${currentPage + 1} de ${pageCount} · ${total} ${total === 1 ? itemLabelOne : itemLabel}`
          : "Nenhum resultado encontrado.";
      }
      if (previous) previous.disabled = currentPage === 0;
      if (next) next.disabled = pageCount === 0 || currentPage >= pageCount - 1;
    };

    search?.addEventListener("input", () => { currentPage = 0; update(); });
    sort?.addEventListener("change", () => { currentPage = 0; update(); });
    previous?.addEventListener("click", () => {
      if (currentPage > 0) { currentPage -= 1; update(); }
    });
    next?.addEventListener("click", () => {
      const pageCount = Math.ceil(matchingItems.length / pageSize);
      if (currentPage + 1 < pageCount) { currentPage += 1; update(); }
    });

    update();
  };

  const init = () => document.querySelectorAll("[data-list-controls]").forEach(setupList);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
