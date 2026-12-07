(() => {
  const panel = document.querySelector("[data-results-panel]");
  const mainForm = document.querySelector("form[data-results-filters]");
  if (!panel || !mainForm) return;

  const normalize = (value) => (value || "")
    .toLocaleLowerCase("pt-BR")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();

  const setStatus = (message) => {
    document.querySelectorAll("[data-results-status]").forEach((node) => {
      node.textContent = message;
    });
  };

  const tabInput = () => document.querySelector("[data-results-tab-input]");

  const buildUrl = (form) => {
    const params = new URLSearchParams();
    new FormData(form).forEach((value, key) => {
      if (value !== "" && value !== null) params.set(key, String(value));
    });
    const url = new URL(form.getAttribute("action") || window.location.pathname, window.location.origin);
    url.search = params.toString();
    return url;
  };

  const load = async (target, { push = true } = {}) => {
    const historyUrl = target.pathname + target.search;
    const fetchParams = new URLSearchParams(target.search);
    fetchParams.set("parcial", "1");
    panel.setAttribute("aria-busy", "true");
    setStatus("Atualizando o painel…");
    try {
      const response = await fetch(`${target.pathname}?${fetchParams.toString()}`, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin",
      });
      if (!response.ok) throw new Error("Falha ao atualizar");
      panel.innerHTML = await response.text();
      if (push) window.history.pushState({}, "", historyUrl);
      initLists();
      setStatus("Painel atualizado.");
    } catch (error) {
      window.location.href = historyUrl;
    } finally {
      panel.removeAttribute("aria-busy");
    }
  };

  const submitPanel = (form) => {
    load(buildUrl(form));
  };

  const switchTab = (link) => {
    const key = link.dataset.resultsTab;
    if (!key) return;
    const input = tabInput();
    if (input) input.value = key;
    panel.querySelectorAll("[data-results-section]").forEach((section) => {
      section.hidden = section.dataset.resultsSection !== key;
    });
    panel.querySelectorAll("[data-results-tab]").forEach((tab) => {
      const current = tab.dataset.resultsTab === key;
      tab.classList.toggle("is-current", current);
      tab.setAttribute("aria-selected", current ? "true" : "false");
    });
    window.history.replaceState({}, "", link.href);
    setStatus("Leitura alterada.");
  };

  document.addEventListener("submit", (event) => {
    const form = event.target.closest("form[data-results-filters]");
    if (!form) return;
    event.preventDefault();
    submitPanel(form);
  });

  document.addEventListener("change", (event) => {
    const field = event.target.closest("[data-auto-submit]");
    if (!field) return;
    const form = field.closest("form[data-results-filters]");
    if (!form) return;
    event.stopPropagation();
    submitPanel(form);
  }, true);

  panel.addEventListener("click", (event) => {
    const tab = event.target.closest("[data-results-tab]");
    if (tab) {
      event.preventDefault();
      switchTab(tab);
      return;
    }
    const link = event.target.closest("[data-results-chip], [data-results-mode], [data-results-link]");
    if (link && link.href) {
      event.preventDefault();
      const input = tabInput();
      if (input && link.dataset.resultsMode) input.value = "matriz";
      const target = new URL(link.href, window.location.origin);
      if (!target.searchParams.get("aba")) {
        target.searchParams.set("aba", input?.value || "visao-geral");
      }
      load(target);
    }
  });

  window.addEventListener("popstate", () => {
    load(new URL(window.location.href));
  });

  function setupList(root) {
    if (root.dataset.listReady === "1") return;
    root.dataset.listReady = "1";
    const body = root.querySelector("[data-list-body]");
    const pagination = root.querySelector("[data-list-pagination]");
    if (!body || !pagination) return;
    const items = Array.from(body.querySelectorAll("[data-list-item]"));
    if (!items.length) return;
    const search = root.querySelector("[data-list-search]");
    const field = root.querySelector("[data-list-sort-field]");
    const direction = root.querySelector("[data-list-sort-direction]");
    const pageSize = Math.max(1, Number.parseInt(root.dataset.pageSize || "8", 10) || 8);
    const previous = pagination.querySelector("[data-page-previous]");
    const next = pagination.querySelector("[data-page-next]");
    const label = pagination.querySelector("[data-page-status]");
    const itemLabel = root.dataset.itemLabel || "itens";
    const itemLabelOne = root.dataset.itemLabelOne || "item";
    let page = 0;
    let rows = [...items];

    const update = () => {
      const query = normalize(search?.value);
      const key = field?.value || "label";
      const factor = direction?.value === "desc" ? -1 : 1;
      rows = items.filter((item) => !query || normalize(item.dataset.label).includes(query));
      rows.sort((a, b) => {
        if (key === "label") {
          return normalize(a.dataset.label).localeCompare(normalize(b.dataset.label), "pt-BR", { numeric: true }) * factor;
        }
        return ((Number.parseFloat(a.dataset[key]) || -1) - (Number.parseFloat(b.dataset[key]) || -1)) * factor;
      });
      const pages = Math.ceil(rows.length / pageSize);
      page = pages ? Math.min(page, pages - 1) : 0;
      const visible = new Set(rows.slice(page * pageSize, page * pageSize + pageSize));
      items.forEach((item) => { item.hidden = !visible.has(item); });
      rows.forEach((item) => body.appendChild(item));
      pagination.hidden = rows.length <= pageSize;
      if (label) {
        const total = rows.length;
        label.textContent = total
          ? `Página ${page + 1} de ${pages} · ${total} ${total === 1 ? itemLabelOne : itemLabel}`
          : "Nenhum resultado encontrado.";
      }
      if (previous) previous.disabled = page === 0;
      if (next) next.disabled = page >= pages - 1;
    };

    search?.addEventListener("input", () => { page = 0; update(); });
    field?.addEventListener("change", () => { page = 0; update(); });
    direction?.addEventListener("change", () => { page = 0; update(); });
    previous?.addEventListener("click", () => { if (page > 0) { page -= 1; update(); } });
    next?.addEventListener("click", () => { if ((page + 1) * pageSize < rows.length) { page += 1; update(); } });
    update();
  }

  function initLists() {
    panel.querySelectorAll("[data-panel-list]").forEach(setupList);
  }

  initLists();
})();
