(() => {
  const normalize = (value) => (value || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim();

  const setupUserList = (root) => {
    const input = root.querySelector("[data-user-search]");
    const rows = Array.from(root.querySelectorAll("[data-user-row]"));
    const counter = root.querySelector("[data-user-count]");
    if (!input || !rows.length) return;

    const total = rows.length;
    const update = () => {
      const query = normalize(input.value);
      let visible = 0;
      rows.forEach((row) => {
        const matches = !query || normalize(row.dataset.userSearchValue).includes(query);
        row.hidden = !matches;
        if (matches) visible += 1;
      });
      if (counter) {
        counter.textContent = query
          ? `Exibindo ${visible} de ${total} contas`
          : `${total} ${total === 1 ? "conta cadastrada" : "contas cadastradas"}`;
      }
    };

    input.addEventListener("input", update);
    update();
  };

  const setupStructureLists = () => {
    document.querySelectorAll("[data-filter-input]").forEach((input) => {
      const selector = input.dataset.filterTarget;
      if (!selector) return;
      const [listSelector, itemSelector] = selector.split(" ");
      const list = document.querySelector(listSelector);
      if (!list) return;
      const items = Array.from(list.querySelectorAll(itemSelector || "li"));
      const empty = document.createElement("li");
      empty.className = "empty-state structure-empty-filter";
      empty.hidden = true;
      empty.textContent = list.dataset.emptyText || "Nenhum item corresponde à pesquisa.";
      list.appendChild(empty);

      input.addEventListener("input", () => {
        const query = normalize(input.value);
        let visible = 0;
        items.forEach((item) => {
          const matches = !query || normalize(item.dataset.filterValue).includes(query);
          item.hidden = !matches;
          if (matches) visible += 1;
        });
        empty.hidden = visible !== 0 || !query;
      });
    });
  };

  const init = () => {
    document.querySelectorAll("[data-user-list]").forEach(setupUserList);
    setupStructureLists();
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
