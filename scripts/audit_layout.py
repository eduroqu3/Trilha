"""Auditoria rápida de overflow horizontal e alvos de toque em 360 px."""
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
PASSWORD = "Trilha"
ADMIN_PASSWORD = "TrilhaAdmin123!"

PAGES = {
    "coordenacao": [
        ("painel", "/conta/painel/"),
        ("ciclos", "/conta/ciclos/"),
        ("ciclo-novo", "/conta/ciclos/novo/"),
        ("resultados", "/conta/resultados/"),
        ("lembretes", "/conta/lembretes/"),
        ("usuarios", "/conta/usuarios/"),
        ("turmas", "/conta/estrutura/"),
    ],
    "professor": [
        ("painel", "/conta/painel/"),
        ("turmas-e-alunos", "/conta/turmas-e-alunos/"),
        ("meus-resultados", "/conta/meus-resultados/"),
    ],
    "aluno": [
        ("painel", "/conta/painel/"),
        ("minhas-avaliacoes", "/conta/avaliacoes/minhas/"),
    ],
    "admin": [
        ("painel", "/conta/administracao/"),
        ("cadastros", "/conta/administracao/cadastros/"),
        ("escolas", "/conta/administracao/escolas/"),
    ],
}

USERS = {
    "coordenacao": ("seed-coordenacao@example.test", PASSWORD),
    "professor": ("seed-docente-1@example.test", PASSWORD),
    "aluno": ("seed-aluno-1@example.test", PASSWORD),
    "admin": ("admin-teste@example.test", ADMIN_PASSWORD),
}

SCRIPT = """
() => {
  const vw = window.innerWidth;
  const out = [];
  document.querySelectorAll('body *').forEach((el) => {
    const style = getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return;
    if (r.right > vw + 1 || r.left < -1) {
      out.push({
        tag: el.tagName.toLowerCase(),
        cls: (el.className && String(el.className).slice(0, 80)) || '',
        left: Math.round(r.left),
        right: Math.round(r.right),
        width: Math.round(r.width),
      });
    }
  });
  return {vw, scrollWidth: document.documentElement.scrollWidth, overflow: out.slice(0, 25)};
}
"""


def login(page, email, password):
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    page.fill('input[name="username"]', email)
    page.fill('input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(viewport={"width": 360, "height": 800}, locale="pt-BR")
    page = context.new_page()
    for role, pages in PAGES.items():
        email, password = USERS[role]
        page.context.clear_cookies()
        login(page, email, password)
        for label, path in pages:
            page.goto(f"{BASE}{path}", wait_until="networkidle")
            result = page.evaluate(SCRIPT)
            status = "OK" if result["scrollWidth"] <= result["vw"] + 1 else "OVERFLOW"
            print(f"{role}/{label}: {status} scrollWidth={result['scrollWidth']} vw={result['vw']}")
            for item in result["overflow"]:
                print(f"  {item['tag']}.{item['cls']} left={item['left']} right={item['right']} width={item['width']}")
    browser.close()
