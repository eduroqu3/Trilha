"""Capturas de tela de todas as telas da TRILHA, por perfil e estado.

Executa apenas contra o servidor local de demonstração (config.settings.demo),
que recusa qualquer banco que não seja o PostgreSQL local `trilha_demo`.

Uso:
    python scripts/run_demo_local.ps1        # em outro terminal
    python scripts/capture_ui.py             # 1440 px e 390 px
    python scripts/capture_ui.py --only 1440 # só um viewport
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.demo")

import django  # noqa: E402

django.setup()

from django.db import connection  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from accounts.models import (  # noqa: E402
    Announcement,
    EvaluationPeriod,
    FeedbackThread,
    TeacherEvaluation,
    User,
)

BASE = "http://127.0.0.1:8000"
OUT = ROOT / "capturas"
PASSWORD = "TrilhaDemo1!"
ADMIN_PASSWORD = "TrilhaAdmin1!"
errors: list[dict] = []
shots: list[dict] = []


def resolve_ids():
    settings = connection.settings_dict
    if not str(settings.get("NAME", "")).startswith("trilha_demo"):
        raise SystemExit("Recusado: use o banco local de demonstração.")
    current = EvaluationPeriod.objects.get(name__startswith="1º Ciclo")
    previous = EvaluationPeriod.objects.get(name__startswith="2º Ciclo")
    draft = EvaluationPeriod.objects.get(name__startswith="3º Ciclo")
    low = min(
        TeacherEvaluation.objects.filter(period=current),
        key=lambda evaluation: evaluation.answer_sheets.count(),
    )
    teacher_eval = TeacherEvaluation.objects.filter(
        period=current, teaching_assignment__teacher__first_name="Marina"
    ).first()
    announcement = Announcement.objects.order_by("-published_at").first()
    thread = FeedbackThread.objects.order_by("-created_at").first()
    teacher_thread = (
        FeedbackThread.objects.filter(teacher__first_name="Marina")
        .order_by("-created_at")
        .first()
    ) or thread
    pending_student = User.objects.get(email="aluno01@trilha.demo")
    pending_eval = TeacherEvaluation.objects.filter(
        period=current,
        teaching_assignment__classroom__enrollments__student=pending_student,
    ).exclude(participations__student=pending_student).first()
    coordinator_student = User.objects.get(email="aluno09@trilha.demo")
    student_user = User.objects.filter(
        email="aluno02@trilha.demo", school=current.school
    ).first()
    return {
        "current": current.pk,
        "previous": previous.pk,
        "draft": draft.pk,
        "school": current.school_id,
        "low": low.pk,
        "teacher_eval": teacher_eval.pk,
        "announcement": announcement.pk,
        "thread": thread.pk,
        "teacher_thread": teacher_thread.pk,
        "pending_eval": pending_eval.pk,
        "coordinator_student": coordinator_student.email,
        "student_edit": student_user.pk,
    }


def login(page, email, password=PASSWORD):
    page.goto(f"{BASE}/conta/entrar/", wait_until="networkidle")
    page.fill('input[name="username"]', email)
    page.fill('input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state("networkidle")


def clean(page):
    page.evaluate(
        """() => {
            document.querySelectorAll('[data-toast]').forEach(el => el.remove());
            document.querySelectorAll('*').forEach(el => {
                if (el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0) {
                    const style = getComputedStyle(el);
                    if (style.overflowX === 'auto') el.scrollLeft = 0;
                }
            });
        }"""
    )


def capture(page, name, full=True):
    page.wait_for_timeout(250)
    if full:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(500)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
    clean(page)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=full)
    shots.append({"file": path.name, "url": page.url, "viewport": page.viewport_size})
    print(f"captura {path.name} -> {page.url}")


def open_help(page):
    page.locator("[data-help-popover] summary").first.click()
    page.wait_for_timeout(200)


def open_modal(page, selector):
    trigger = page.locator(selector).first
    if trigger.count():
        trigger.click()
        page.wait_for_timeout(350)


def goto(page, path):
    page.goto(f"{BASE}{path}", wait_until="networkidle")


def run_public(browser, width, height, suffix):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))
    goto(page, "/")
    capture(page, f"landing-{suffix}")
    goto(page, "/conta/entrar/")
    capture(page, f"login-{suffix}", full=False)
    if suffix == "1440":
        goto(page, "/conta/criar-conta/")
        capture(page, "cadastro-1440")
        goto(page, "/conta/senha/redefinir/")
        capture(page, "recuperar-senha-1440", full=False)
    context.close()


def run_coordinator(browser, width, height, suffix, ids):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))
    login(page, "coordenacao@trilha.demo")

    goto(page, "/conta/painel/")
    capture(page, f"coordenacao-painel-{suffix}")
    open_help(page)
    capture(page, f"coordenacao-painel-ajuda-{suffix}", full=False)

    for label, path, action in [
        ("perfil", "/conta/perfil/", None),
        ("escola", "/conta/escola/", None),
        ("usuarios", "/conta/usuarios/", None),
        ("convite", "/conta/convidar/", None),
        ("usuario-editar", f"/conta/usuarios/{ids['student_edit']}/editar/", None),
        ("estrutura", "/conta/estrutura/", None),
        ("estrutura-turma-nova", "/conta/estrutura/turmas/criar/", None),
        ("estrutura-disciplina-nova", "/conta/estrutura/disciplinas/criar/", None),
        ("estrutura-vinculo-novo", "/conta/estrutura/vinculos/criar/", None),
        ("ciclos", "/conta/ciclos/", None),
        ("ciclo-detalhe", f"/conta/ciclos/{ids['current']}/", None),
        ("ciclo-rascunho", f"/conta/ciclos/{ids['draft']}/", None),
        ("ciclo-novo", "/conta/ciclos/novo/", None),
        ("ciclo-questionario", f"/conta/ciclos/{ids['draft']}/configurar/questionario/", None),
        ("ciclo-participantes", f"/conta/ciclos/{ids['draft']}/configurar/vinculos/", None),
        ("ciclo-revisao", f"/conta/ciclos/{ids['draft']}/configurar/revisao/", None),
        ("ciclo-previa", f"/conta/ciclos/{ids['draft']}/questionario/previa/", None),
        ("resultados", "/conta/resultados/", None),
        ("resultados-vinculo", "/conta/resultados/?aba=vinculo", None),
        ("resultados-professor", "/conta/resultados/?aba=professor", None),
        ("resultados-disciplina", "/conta/resultados/?aba=disciplina", None),
        ("resultados-turma", "/conta/resultados/?aba=turma", None),
        ("resultados-comparar", "/conta/resultados/?aba=comparar", None),
        ("resultados-insuficientes", f"/conta/avaliacoes/professor/{ids['low']}/resultados/", None),
        ("moderacao", "/conta/moderacao/", None),
        ("lembretes", "/conta/lembretes/", None),
        ("lembretes-previa", "/conta/lembretes/previa/", None),
        ("devolutivas", "/conta/devolutivas/", None),
        ("devolutiva-detalhe", f"/conta/devolutivas/{ids['thread']}/", None),
        ("devolutiva-nova", "/conta/devolutivas/nova/", None),
        ("avisos", "/conta/avisos/gestao/", None),
    ]:
        goto(page, path)
        capture(page, f"coordenacao-{label}-{suffix}", full=not (suffix == "390" and label == "ciclos"))
    context.close()


def run_teacher(browser, width, height, suffix, ids):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))
    login(page, "docente.marina@trilha.demo")

    goto(page, "/conta/painel/")
    capture(page, f"professor-painel-{suffix}")
    open_help(page)
    capture(page, f"professor-painel-ajuda-{suffix}", full=False)

    for label, path, action in [
        ("perfil", "/conta/perfil/", None),
        ("meus-resultados", "/conta/meus-resultados/", None),
        ("resultado-avaliacao", f"/conta/avaliacoes/professor/{ids['teacher_eval']}/resultados/", None),
        ("turmas-e-alunos", "/conta/turmas-e-alunos/", None),
        ("turma-alunos", "/conta/turmas-e-alunos/", "class"),
        ("devolutivas", "/conta/devolutivas/", None),
        ("devolutiva-detalhe", f"/conta/devolutivas/{ids['teacher_thread']}/", None),
        ("incluir-aluno", "/conta/convidar/", None),
    ]:
        goto(page, path)
        if action == "class":
            open_modal(page, '[data-modal-open^="class-"]')
        capture(page, f"professor-{label}-{suffix}")
    context.close()


def run_student(browser, width, height, suffix, ids):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))
    login(page, "aluno01@trilha.demo")

    goto(page, "/conta/painel/")
    capture(page, f"aluno-painel-{suffix}")
    open_help(page)
    capture(page, f"aluno-painel-ajuda-{suffix}", full=False)

    for label, path, action in [
        ("minhas-avaliacoes", "/conta/avaliacoes/minhas/", None),
        ("avaliacao", f"/conta/avaliacoes/professor/{ids['pending_eval']}/", None),
        ("painel-turmas", "/conta/painel/", "classes"),
        ("painel-avisos", "/conta/painel/", "announcements"),
        ("avisos", "/conta/avisos/", None),
        ("perfil", "/conta/perfil/", None),
    ]:
        goto(page, path)
        if action == "classes":
            open_modal(page, '[data-modal-open="student-classes-dialog"]')
        elif action == "announcements":
            open_modal(page, '[data-modal-open="student-announcements-dialog"]')
        capture(page, f"aluno-{label}-{suffix}")
    context.close()

    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    login(page, ids["coordinator_student"])
    goto(page, "/conta/avaliacoes/coordenacao/")
    capture(page, f"aluno-avaliacao-coordenacao-{suffix}")
    context.close()


def run_admin(browser, width, height, suffix, ids):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
    page = context.new_page()
    page.on("console", lambda msg: errors.append({"url": page.url, "type": msg.type, "text": msg.text}) if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append({"url": page.url, "type": "pageerror", "text": str(exc)}))
    login(page, "admin@trilha.demo", ADMIN_PASSWORD)

    for label, path in [
        ("painel", "/conta/administracao/"),
        ("escolas", "/conta/administracao/escolas/"),
        ("escola-detalhe", f"/conta/administracao/escolas/{ids['school']}/"),
        ("modo-demonstrativo", "/conta/administracao/modo-demonstrativo/"),
        ("cadastros", "/conta/administracao/cadastros/"),
    ]:
        goto(page, path)
        capture(page, f"admin-{label}-{suffix}")
    context.close()


def main():
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    ids = resolve_ids()
    print("IDs do cenário:", ids)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        if only in (None, "1440"):
            run_public(browser, 1440, 1000, "1440")
            run_coordinator(browser, 1440, 1000, "1440", ids)
            run_teacher(browser, 1440, 1000, "1440", ids)
            run_student(browser, 1440, 1000, "1440", ids)
            run_admin(browser, 1440, 1000, "1440", ids)
        if only in (None, "390"):
            run_public(browser, 390, 844, "390")
            run_coordinator(browser, 390, 844, "390", ids)
            run_teacher(browser, 390, 844, "390", ids)
            run_student(browser, 390, 844, "390", ids)
            run_admin(browser, 390, 844, "390", ids)
        browser.close()

    (OUT / "capturas.json").write_text(json.dumps(shots, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "console-errors.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(shots)} capturas; {len(errors)} erros de console")


if __name__ == "__main__":
    main()
