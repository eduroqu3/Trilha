"""Capturas de tela por perfil, tela e estado, em 1440 px e 360 px."""
from pathlib import Path
import json

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "capturas"
OUT.mkdir(exist_ok=True)
PASSWORD = "Trilha"
ADMIN_PASSWORD = "TrilhaAdmin123!"
errors = []
shots = []


def login(page, email, password=PASSWORD):
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    page.fill('input[name="username"]', email)
    page.fill('input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")


def capture(page, name, full=True):
    page.wait_for_timeout(350)
    # Imagens com loading="lazy" abaixo da dobra só carregam após rolagem.
    if full:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(700)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=full)
    shots.append({"file": path.name, "url": page.url, "viewport": page.viewport_size})
    print(f"captura {path.name} -> {page.url}")


def run_for_viewport(browser, width, height, suffix, roles):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=1,
        locale="pt-BR",
    )
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))

    page.goto(BASE, wait_until="networkidle")
    capture(page, f"landing-{suffix}")
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    capture(page, f"login-{suffix}")

    for role, email, password, pages in roles:
        page.context.clear_cookies()
        login(page, email, password)
        for label, path, action in pages:
            page.goto(f"{BASE}{path}", wait_until="networkidle")
            if action == "help":
                page.click("[data-help-popover] summary")
            elif action == "student_classes":
                page.click('[data-modal-open="student-classes-dialog"]')
            elif action == "student_announcements":
                page.click('[data-modal-open="student-announcements-dialog"]')
            elif action == "class_dialog":
                trigger = page.locator('[data-modal-open^="class-"]').first
                if trigger.count():
                    trigger.click()
            elif action == "wizard_dialog":
                trigger = page.locator('[data-modal-open]').first
                if trigger.count():
                    trigger.click()
            capture(page, f"{role}-{label}-{suffix}")

    context.close()


roles_1440 = [
    ("coordenacao", "seed-coordenacao@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("ciclos", "/conta/ciclos/", None),
        ("ciclo-novo", "/conta/ciclos/novo/", None),
        ("resultados", "/conta/resultados/", None),
        ("resultados-vinculo", "/conta/resultados/?aba=vinculo", None),
        ("lembretes", "/conta/lembretes/", None),
        ("usuarios", "/conta/usuarios/", None),
        ("turmas", "/conta/estrutura/", None),
    ]),
    ("professor", "seed-docente-1@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("turmas-e-alunos", "/conta/turmas-e-alunos/", None),
        ("turma-alunos", "/conta/turmas-e-alunos/", "class_dialog"),
        ("meus-resultados", "/conta/meus-resultados/", None),
    ]),
    ("aluno", "seed-aluno-1@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("minhas-avaliacoes", "/conta/avaliacoes/minhas/", None),
        ("painel-turmas", "/conta/painel/", "student_classes"),
        ("painel-avisos", "/conta/painel/", "student_announcements"),
    ]),
    ("admin", "admin-teste@example.test", ADMIN_PASSWORD, [
        ("painel", "/conta/administracao/", None),
        ("cadastros", "/conta/administracao/cadastros/", None),
        ("escolas", "/conta/administracao/escolas/", None),
    ]),
]

roles_360 = [
    ("coordenacao", "seed-coordenacao@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("ciclos", "/conta/ciclos/", None),
        ("ciclo-novo", "/conta/ciclos/novo/", None),
        ("resultados", "/conta/resultados/", None),
        ("resultados-vinculo", "/conta/resultados/?aba=vinculo", None),
        ("lembretes", "/conta/lembretes/", None),
        ("usuarios", "/conta/usuarios/", None),
    ]),
    ("professor", "seed-docente-1@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("turmas-e-alunos", "/conta/turmas-e-alunos/", None),
        ("turma-alunos", "/conta/turmas-e-alunos/", "class_dialog"),
        ("meus-resultados", "/conta/meus-resultados/", None),
    ]),
    ("aluno", "seed-aluno-1@example.test", PASSWORD, [
        ("painel", "/conta/painel/", None), ("painel-ajuda", "/conta/painel/", "help"),
        ("minhas-avaliacoes", "/conta/avaliacoes/minhas/", None),
        ("painel-avisos", "/conta/painel/", "student_announcements"),
    ]),
    ("admin", "admin-teste@example.test", ADMIN_PASSWORD, [
        ("painel", "/conta/administracao/", None),
        ("cadastros", "/conta/administracao/cadastros/", None),
    ]),
]

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    run_for_viewport(browser, 1440, 1000, "1440", roles_1440)
    run_for_viewport(browser, 360, 800, "360", roles_360)
    browser.close()

(OUT / "capturas.json").write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "console-errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{len(shots)} capturas; {len(errors)} erros de console")

