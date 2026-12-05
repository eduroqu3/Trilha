"""Auditoria manual assistida: foco, nomes acessíveis, modais e gráficos."""
from pathlib import Path
import json

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "capturas"
PASSWORD = "Trilha"
findings = []


def login(page, email, password=PASSWORD):
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    page.fill('input[name="username"]', email)
    page.fill('input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")


def audit_page(page, label):
    data = page.evaluate(
        """
        () => {
          const visible = (el) => {
            const s = getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0;
          };
          const name = (el) =>
            (el.getAttribute('aria-label') || el.getAttribute('title') ||
             (el.innerText || '').trim() || el.getAttribute('alt') || '').slice(0, 90);
          const controls = [...document.querySelectorAll('button, a[href], input, select, textarea, summary')]
            .filter(visible)
            .filter((el) => !name(el) && !el.labels?.length);
          const inputsWithoutLabel = [...document.querySelectorAll('input:not([type="hidden"]), select, textarea')]
            .filter(visible)
            .filter((el) => !el.labels?.length && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby'));
          const imagesWithoutAlt = [...document.querySelectorAll('img')]
            .filter(visible)
            .filter((el) => !el.hasAttribute('alt'));
          const tables = [...document.querySelectorAll('table')].filter(visible).map((table) => ({
            caption: (table.querySelector('caption')?.innerText || '').trim().slice(0, 80),
            headers: [...table.querySelectorAll('thead th')].map((th) => (th.innerText || '').trim()),
          }));
          const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(visible)
            .map((h) => ({ level: Number(h.tagName[1]), text: (h.innerText || '').trim().slice(0, 70) }));
          return {
            title: document.title,
            lang: document.documentElement.lang,
            h1Count: document.querySelectorAll('h1').length,
            landmarks: {
              header: document.querySelectorAll('header').length,
              nav: document.querySelectorAll('nav').length,
              main: document.querySelectorAll('main').length,
              footer: document.querySelectorAll('footer').length,
            },
            controlsWithoutName: controls.map((el) => `${el.tagName.toLowerCase()}.${el.className}`),
            inputsWithoutLabel: inputsWithoutLabel.map((el) => `${el.tagName.toLowerCase()}[name=${el.name}]`),
            imagesWithoutAlt: imagesWithoutAlt.map((el) => el.src),
            tables,
            headings,
          };
        }
        """
    )
    findings.append({"page": label, "kind": "estrutura", **data})


def ax_summary(page, label):
    cdp = page.context.new_cdp_session(page)
    nodes = cdp.send("Accessibility.getFullAXTree")["nodes"]
    counts = {}
    unnamed = []
    landmarks = []
    for node in nodes:
        if node.get("ignored"):
            continue
        role = (node.get("role") or {}).get("value", "")
        name = ((node.get("name") or {}).get("value") or "").strip()
        counts[role] = counts.get(role, 0) + 1
        if role in {"button", "link", "textbox", "combobox", "checkbox", "radio", "tab"} and not name:
            unnamed.append(role)
        if role in {"banner", "main", "navigation", "contentinfo", "dialog"}:
            landmarks.append(role)
    findings.append({
        "page": label,
        "kind": "arvore-acessibilidade",
        "roles": dict(sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:12]),
        "landmarks": sorted(set(landmarks)),
        "controlesSemNome": unnamed,
    })


def keyboard_help(page, label):
    page.goto(f"{BASE}/conta/painel/", wait_until="networkidle")
    summary = page.locator("[data-help-popover] summary")
    summary.focus()
    page.keyboard.press("Enter")
    opened = page.locator("[data-help-popover]").evaluate("el => el.open")
    page.keyboard.press("Escape")
    closed = page.locator("[data-help-popover]").evaluate("el => !el.open")
    focus_returned = summary.evaluate("el => document.activeElement === el")
    findings.append({
        "page": label,
        "kind": "teclado",
        "helpOpenedWithEnter": opened,
        "helpClosedWithEscape": closed,
        "helpFocusReturned": focus_returned,
    })


def keyboard_skip_link(page, label):
    page.goto(f"{BASE}/conta/painel/", wait_until="networkidle")
    page.keyboard.press("Tab")
    active = page.evaluate("() => ({tag: document.activeElement.tagName, cls: document.activeElement.className, text: (document.activeElement.innerText || '').trim()})")
    findings.append({"page": label, "kind": "teclado", "firstTab": active})


def modal_check(page, label):
    page.goto(f"{BASE}/conta/painel/", wait_until="networkidle")
    opener = page.locator('[data-modal-open="student-classes-dialog"]')
    opener.click()
    page.wait_for_timeout(120)
    state = page.evaluate(
        """
        () => {
          const d = document.querySelector('#student-classes-dialog');
          return {
            open: d.open,
            focusInside: d.contains(document.activeElement),
            bodyLocked: document.body.classList.contains('has-modal'),
            label: d.getAttribute('aria-labelledby'),
          };
        }
        """
    )
    page.keyboard.press("Escape")
    page.wait_for_timeout(120)
    after = page.evaluate(
        """
        () => {
          const d = document.querySelector('#student-classes-dialog');
          return {open: d.open, focusReturned: document.activeElement === document.querySelector('[data-modal-open="student-classes-dialog"]')};
        }
        """
    )
    findings.append({"page": label, "kind": "modal", "opened": state, "afterEscape": after})


def chart_check(page, label):
    page.goto(f"{BASE}/conta/meus-resultados/", wait_until="networkidle")
    chart = page.evaluate(
        """
        () => {
          const svg = document.querySelector('.chart-figure svg');
          const table = document.querySelector('.chart-figure + .table-wrap table, .table-wrap table');
          return {
            chartVisible: !!svg,
            svgRole: svg?.getAttribute('role') || null,
            svgLabel: svg?.getAttribute('aria-label') || null,
            hasTableAlternative: !!table,
            tableCaption: (table?.querySelector('caption')?.innerText || '').trim(),
          };
        }
        """
    )
    findings.append({"page": label, "kind": "grafico", **chart})


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="pt-BR")
    page = context.new_page()

    login(page, "seed-coordenacao@example.test")
    for label, path in [
        ("coordenacao-painel", "/conta/painel/"),
        ("coordenacao-resultados", "/conta/resultados/"),
        ("coordenacao-lembretes", "/conta/lembretes/"),
        ("coordenacao-usuarios", "/conta/usuarios/"),
    ]:
        page.goto(f"{BASE}{path}", wait_until="networkidle")
        audit_page(page, label)
        ax_summary(page, label)
    keyboard_help(page, "coordenacao-painel")
    keyboard_skip_link(page, "coordenacao-painel")

    page.context.clear_cookies()
    login(page, "seed-docente-1@example.test")
    page.goto(f"{BASE}/conta/meus-resultados/", wait_until="networkidle")
    audit_page(page, "professor-meus-resultados")
    ax_summary(page, "professor-meus-resultados")
    chart_check(page, "professor-meus-resultados")

    page.context.clear_cookies()
    login(page, "seed-aluno-1@example.test")
    page.goto(f"{BASE}/conta/painel/", wait_until="networkidle")
    audit_page(page, "aluno-painel")
    ax_summary(page, "aluno-painel")
    modal_check(page, "aluno-painel")

    browser.close()

(OUT / "accessibility-audit.json").write_text(
    json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8"
)
for item in findings:
    print(json.dumps(item, ensure_ascii=False))
