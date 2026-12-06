"""Capturas das páginas de erro e das mensagens de email da TRILHA.

Renderiza as páginas reais (handlers 403/404/500, ativação expirada,
confirmação de email e cadastro pendente) e os emails reais (templates
HTML com o mesmo contexto usado por `send_once`), salva o HTML em
`capturas/_html` e tira screenshots em 1440 px e 390 px.

Os arquivos estáticos (CSS e logo) são carregados do servidor local de
demonstração, que precisa estar rodando em http://127.0.0.1:8000
(`scripts/run_demo_local.ps1`).

Uso:
    .\\.venv\\Scripts\\python.exe scripts\\capture_errors_and_emails.py
    .\\.venv\\Scripts\\python.exe scripts\\capture_errors_and_emails.py --only 1440
"""
from __future__ import annotations

import json
import os
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.demo")

import django  # noqa: E402

django.setup()

from django.core.exceptions import PermissionDenied  # noqa: E402
from django.template.loader import render_to_string  # noqa: E402
from django.test import Client, override_settings  # noqa: E402
from django.urls import clear_url_caches, path  # noqa: E402
from django.utils import timezone  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import config.urls as root_urls  # noqa: E402
from accounts.models import Invitation, School, User  # noqa: E402
from accounts.utils import create_invitation  # noqa: E402

BASE = "http://127.0.0.1:8000"
OUT = ROOT / "capturas"
OUT_ERRORS = OUT / "erros"
OUT_EMAILS = OUT / "emails"
OUT_HTML = OUT / "_html"
LINK = "https://trilha.app/conta/painel/"
SCHOOL = "Escola Horizonte"
records: list[dict] = []


def _raise_403(request):
    raise PermissionDenied("captura")


def _raise_500(request):
    raise RuntimeError("falha simulada para captura da página 500")


def install_preview_routes():
    """Rotas temporárias em memória para renderizar 403 e 500 reais."""
    root_urls.urlpatterns.insert(3, path("_previa/erro-403/", _raise_403))
    root_urls.urlpatterns.insert(4, path("_previa/erro-500/", _raise_500))
    clear_url_caches()


def absolute_static(html: str) -> str:
    return html.replace("/static/", f"{BASE}/static/")


def save_html(name: str, html: str) -> Path:
    OUT_HTML.mkdir(parents=True, exist_ok=True)
    target = OUT_HTML / f"{name}.html"
    target.write_text(absolute_static(html), encoding="utf-8")
    return target


def collect_error_pages():
    pages = []
    demo_school = School.objects.get(name__startswith="Escola Horizonte")
    coordinator = User.objects.filter(school=demo_school, role=User.Role.COORDINATOR).first()
    with override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver", "127.0.0.1"]):
        client = Client(raise_request_exception=False)
        pages.append(("403", "Acesso reservado (403)", client.get("/_previa/erro-403/")))
        pages.append(("404", "Página não encontrada (404)", client.get("/conta/endereco-que-nao-existe/")))
        pages.append(("500", "Instabilidade temporária (500)", client.get("/_previa/erro-500/")))
        pages.append((
            "confirmacao-email-invalida",
            "Confirmação de email inválida (410)",
            client.get("/conta/confirmar-email-escola/token-invalido/"),
        ))
        invitation, raw_token = create_invitation(
            email="convite-expirado@trilha.demo", school=demo_school,
            role=User.Role.STUDENT, invited_by=coordinator, classroom=None,
        )
        Invitation.objects.filter(pk=invitation.pk).update(expires_at=timezone.now() - timedelta(days=2))
        try:
            pages.append((
                "ativacao-expirada",
                "Convite expirado (410)",
                client.get(f"/conta/ativar/{raw_token}/"),
            ))
        finally:
            Invitation.objects.filter(pk=invitation.pk).delete()
    html = render_to_string("accounts/registration_pending.html", {
        "school": demo_school, "email": "ana.silva@escolahorizonte.demo", "first_name": "Ana",
    })
    pages.append(("cadastro-pendente", "Cadastro aguardando aprovação", _Rendered(html, 200)))
    result = []
    for slug, title, response in pages:
        html = response.content.decode("utf-8")
        result.append({
            "slug": slug, "title": title, "status": response.status_code,
            "path": str(save_html(f"erro-{slug}", html)),
        })
    return result


class _Rendered:
    """Resposta mínima para páginas renderizadas fora do ciclo de requisição."""

    def __init__(self, html, status_code):
        self.content = html.encode("utf-8")
        self.status_code = status_code


def notification(slug, title, subject, heading, detail, eyebrow="LEMBRETE",
                 cta="Abrir a TRILHA", footer=None, first_name="Marina", link=LINK, school=SCHOOL):
    footer = footer or (
        "Você recebeu este lembrete porque participa da TRILHA. "
        "Nenhuma ação é necessária se o assunto já estiver resolvido."
    )
    context = {
        "subject": subject, "heading": heading, "detail": detail, "link": link,
        "cta_label": cta, "eyebrow": eyebrow, "footer": footer,
        "first_name": first_name, "school_name": school, "kind": slug,
    }
    return slug, title, subject, "accounts/email_notification.html", context


def email_catalog():
    demo_school = School.objects.get(name__startswith="Escola Horizonte")
    coordinator = User.objects.filter(school=demo_school, role=User.Role.COORDINATOR).first()
    student = User.objects.get(email="aluno01@trilha.demo")
    emails = [
        # --- avisos novos desta versão -------------------------------------
        notification(
            "nova-turma", "Aluno incluído em turma", "Você foi incluído em uma turma na TRILHA",
            "Uma nova turma no seu caminho.",
            "Seu acesso foi vinculado à turma 1º Ano A por Marina Prado. "
            "As avaliações abertas para essa turma já aparecem no seu painel.",
            eyebrow="NOVA TURMA", cta="Abrir meu painel", first_name="Ana",
            footer="Você recebeu este aviso porque sua escola vinculou seu acesso a uma turma.",
        ),
        notification(
            "convite-aceito", "Convite aceito", "Seu convite da TRILHA foi aceito",
            "O convite foi aceito.",
            "Ana Silva ativou o acesso à TRILHA e já faz parte da turma 1º Ano A.",
            eyebrow="CONVITE ACEITO", cta="Abrir meu painel", first_name="Marina",
            footer="Você recebeu este aviso porque convidou esta pessoa para a TRILHA.",
        ),
        notification(
            "senha-alterada", "Senha alterada (segurança)", "Sua senha foi alterada na TRILHA",
            "Sua senha foi alterada.",
            "A troca foi registrada agora há pouco. Se não foi você quem alterou, "
            "use “Esqueci minha senha” para recuperar o acesso e avise a coordenação da escola.",
            eyebrow="SEGURANÇA DA CONTA", cta="Revisar meu perfil",
            footer="Este é um aviso automático de segurança. Nenhuma senha é enviada por email.",
        ),
        notification(
            "email-alterado", "Email de acesso alterado (segurança)", "Seu email de acesso foi atualizado na TRILHA",
            "Este é o seu novo email de acesso.",
            "A partir de agora, entre na TRILHA com este endereço. "
            "Se você não pediu a troca, fale com a administração da TRILHA.",
            eyebrow="SEGURANÇA DA CONTA", cta="Abrir meu perfil", first_name="",
            footer="Este é um aviso automático de segurança. Nenhuma senha é enviada por email.",
            link="https://trilha.app/conta/perfil/", school="",
        ),
        notification(
            "credencial-provisoria", "Credencial provisória", "Uma nova credencial provisória foi gerada na TRILHA",
            "Sua coordenação gerou um novo acesso provisório.",
            "Peça a credencial provisória a quem gerou o acesso e troque a senha no primeiro login. "
            "Por segurança, a senha provisória nunca é enviada por email.",
            eyebrow="ACESSO PROVISÓRIO", cta="Trocar minha senha", first_name="Ana",
            footer="Você recebeu este aviso porque a coordenação da sua escola redefiniu seu acesso.",
            link="https://trilha.app/conta/perfil/senha/",
        ),
        notification(
            "acesso-desativado", "Acesso desativado", "Seu acesso à TRILHA foi desativado",
            "Seu acesso foi desativado.",
            "A coordenação de Escola Horizonte desativou seu acesso à área interna. "
            "O histórico da sua participação continua preservado.",
            eyebrow="ACESSO DESATIVADO", cta="Conhecer a TRILHA", school="",
            footer="Se você acredita que isto foi um engano, fale com a coordenação da sua escola.",
            link="https://trilha.app/",
        ),
        notification(
            "acesso-reativado", "Acesso reativado", "Seu acesso à TRILHA foi reativado",
            "Seu acesso voltou.",
            "A coordenação de Escola Horizonte reativou seu acesso. Entre com sua senha atual; "
            "se ela não funcionar, peça uma credencial provisória.",
            eyebrow="ACESSO REATIVADO", cta="Entrar na TRILHA",
            footer="Você recebeu este aviso porque seu acesso foi reativado na TRILHA.",
            link="https://trilha.app/conta/entrar/",
        ),
        notification(
            "ciclo-aberto", "Ciclo aberto para professores", "Ciclo aberto na TRILHA: 1º Ciclo 2026",
            "Um ciclo de escuta foi aberto.",
            "O ciclo “1º Ciclo 2026” está aberto de 02/03/2026 a 20/03/2026. "
            "Acompanhe a participação e os resultados liberados na sua área.",
            eyebrow="CICLO ABERTO", cta="Ver meus resultados",
            footer="Você recebeu este aviso porque leciona em turmas participantes deste ciclo.",
            link="https://trilha.app/conta/meus-resultados/",
        ),
        notification(
            "resultados-liberados", "Resultados liberados", "Seus resultados foram liberados na TRILHA",
            "Já é possível ler os resultados deste ciclo.",
            "O ciclo “1º Ciclo 2026” alcançou o mínimo de 5 respostas na avaliação de Projeto "
            "em 1º Ano A. Os indicadores continuam agregados, sem identificar estudantes.",
            eyebrow="RESULTADOS LIBERADOS", cta="Ver meus resultados",
            footer="Você recebeu este aviso porque leciona nesta turma. Nenhuma resposta individual é enviada por email.",
            link="https://trilha.app/conta/meus-resultados/",
        ),
        notification(
            "comentario-publicado", "Comentário publicado", "Um novo comentário foi publicado nos seus resultados",
            "Há um comentário novo na sua escuta.",
            "A coordenação revisou e liberou um comentário anônimo do ciclo “1º Ciclo 2026”. "
            "O texto aparece na leitura dos resultados; o estudante não é identificado em nenhum momento.",
            eyebrow="COMENTÁRIO PUBLICADO", cta="Ler meus resultados",
            footer="Você recebeu este aviso porque é o professor desta avaliação. Comentários passam por moderação antes da publicação.",
            link="https://trilha.app/conta/meus-resultados/",
        ),
        notification(
            "escola-desativada", "Escola desativada", "O acesso da escola Escola Horizonte foi desativado na TRILHA",
            "O acesso da escola está pausado.",
            "A administração desativou temporariamente o acesso da escola. Enquanto isso, a área interna "
            "fica indisponível para todos os perfis, e o histórico permanece preservado.",
            eyebrow="ESCOLA DESATIVADA", cta="Conhecer a TRILHA", first_name="Helena", school="",
            footer="Se você precisa de mais informações, responda à administração da TRILHA.",
            link="https://trilha.app/",
        ),
        notification(
            "escola-reativada", "Escola reativada", "O acesso da escola Escola Horizonte foi reativado na TRILHA",
            "A escola voltou a operar na TRILHA.",
            "A administração reativou o acesso da escola. Ciclos, resultados, devolutivas e avisos "
            "voltaram a funcionar para todos os perfis.",
            eyebrow="ESCOLA REATIVADA", cta="Abrir o painel", first_name="Helena",
            footer="Você recebeu este aviso porque coordena esta escola na TRILHA.",
        ),
        notification(
            "escola-removida", "Escola removida", "A escola Escola Horizonte foi removida da TRILHA",
            "A escola foi removida da operação.",
            "A administração removeu esta escola da TRILHA e desativou os acessos. O histórico de ciclos "
            "e respostas permanece preservado no banco, sem exibição na área interna.",
            eyebrow="ESCOLA REMOVIDA", cta="Conhecer a TRILHA", first_name="Helena", school="",
            footer="Este é um aviso automático sobre a operação da TRILHA.",
            link="https://trilha.app/",
        ),
        # --- avisos que já existiam ----------------------------------------
        notification(
            "novo-cadastro", "Novo cadastro de escola (admin)", "Novo cadastro de escola para revisar",
            "Novo cadastro de escola",
            "Ana Silva cadastrou a escola Colégio Novo Tempo. Revise os dados e aprove ou recuse o acesso.",
            eyebrow="NOVO CADASTRO", cta="Revisar cadastro", first_name="",
            footer="Este aviso é enviado aos administradores da TRILHA quando uma escola se cadastra.",
            link="https://trilha.app/conta/administracao/cadastros/", school="",
        ),
        notification(
            "escola-aprovada", "Escola aprovada", "Escola aprovada: confirme seu email na TRILHA",
            "Confirme seu email",
            "A escola Colégio Novo Tempo foi aprovada. Confirme que este endereço pertence a você "
            "para liberar o primeiro acesso à TRILHA. O link expira em 3 dias.",
            eyebrow="ESCOLA APROVADA", cta="Confirmar meu email", first_name="Ana", school="",
            footer="Este é um aviso automático sobre a análise do cadastro. O link expira em 3 dias.",
            link="https://trilha.app/conta/confirmar-email-escola/exemplo/",
        ),
        notification(
            "escola-recusada", "Escola recusada", "Cadastro de escola não aprovado na TRILHA",
            "Cadastro não aprovado",
            "O cadastro da escola Colégio Novo Tempo não foi aprovado nesta análise. "
            "A observação da administração aparece na página de cadastro.",
            eyebrow="CADASTRO RECUSADO", cta="Conhecer a TRILHA", first_name="Ana", school="",
            footer="Este é um aviso automático sobre a análise do cadastro. Se precisar de mais informações, responda à administração da TRILHA.",
            link="https://trilha.app/",
        ),
        notification(
            "nova-devolutiva", "Nova devolutiva", "Nova devolutiva na TRILHA",
            "Nova devolutiva na TRILHA",
            "A coordenação abriu uma conversa sobre o acompanhamento das suas turmas.",
            cta="Abrir as devolutivas", link="https://trilha.app/conta/devolutivas/",
        ),
        notification(
            "resposta-devolutiva", "Resposta de devolutiva", "Nova mensagem de devolutiva na TRILHA",
            "Nova mensagem de devolutiva na TRILHA",
            "Há uma nova mensagem na conversa “Acompanhamento do 1º bimestre”.",
            cta="Ler a mensagem", link="https://trilha.app/conta/devolutivas/",
        ),
        notification(
            "novo-aviso", "Novo aviso da escola", "Novo aviso na TRILHA",
            "Novo aviso na TRILHA",
            "A coordenação publicou o aviso “Reunião de conselho na próxima semana”.",
            cta="Ler os avisos", link="https://trilha.app/conta/avisos/",
        ),
        notification(
            "lembrete-avaliacao-aberta", "Lembrete: avaliação aberta",
            "Uma avaliação está aberta na TRILHA", "Há uma nova avaliação aberta para você.",
            "O ciclo “1º Ciclo 2026” está em andamento. Sua participação é anônima e ajuda a escola "
            "a escutar os estudantes.", first_name="Ana", link="https://trilha.app/conta/painel/",
        ),
        notification(
            "lembrete-avaliacao-encerrando", "Lembrete: avaliação encerrando",
            "Lembrete: avaliação próxima do encerramento na TRILHA", "O ciclo está perto de encerrar.",
            "O ciclo “1º Ciclo 2026” termina em 2 dia(s) (20/03/2026). Se você ainda não participou, "
            "este é um bom momento. Sua resposta continua anônima.",
            first_name="Ana", link="https://trilha.app/conta/painel/",
        ),
        notification(
            "lembrete-ciclo-coordenacao", "Lembrete: ciclo encerrando (coordenação)",
            "Um ciclo de avaliação está próximo do encerramento na TRILHA",
            "Um ciclo de escuta está perto de encerrar.",
            "O ciclo “1º Ciclo 2026” termina em 2 dia(s) (20/03/2026). Acompanhe a participação em Resultados.",
            first_name="Helena", cta="Abrir os resultados", link="https://trilha.app/conta/resultados/",
        ),
        notification(
            "lembrete-devolutiva", "Lembrete: devolutiva aguardando",
            "Lembrete: há uma devolutiva aguardando resposta na TRILHA",
            "Há uma devolutiva aguardando você.",
            "A conversa “Acompanhamento do 1º bimestre” está aberta para a sua resposta na área interna.",
            cta="Responder a devolutiva", link="https://trilha.app/conta/devolutivas/",
        ),
        notification(
            "lembrete-moderacao", "Lembrete: moderação pendente",
            "Há um comentário aguardando moderação na TRILHA", "Um comentário aguarda revisão.",
            "A moderação protege estudantes e professores antes de qualquer exibição na área interna.",
            first_name="Helena", cta="Abrir a moderação", link="https://trilha.app/conta/moderacao/",
        ),
        notification(
            "lembrete-avaliacao-coordenacao", "Lembrete: avaliação da coordenação",
            "Sua avaliação da coordenação está disponível na TRILHA", "Você já pode avaliar a coordenação.",
            "A resposta é anônima, sem texto e disponível novamente após o intervalo de 90 dias.",
            first_name="Ana", cta="Avaliar a coordenação",
            link="https://trilha.app/conta/avaliacoes/coordenacao/",
        ),
    ]
    emails.append((
        "convite", "Convite de acesso", "Convite para a TRILHA",
        "accounts/invitation_email.html",
        {
            "school_name": demo_school.name, "role_label": "professor(a)",
            "invite_url": "https://trilha.app/conta/ativar/exemplo-de-token/",
        },
    ))
    emails.append((
        "redefinicao-senha", "Redefinição de senha", "Redefinição de senha na TRILHA",
        "registration/password_reset_email.html",
        {
            "user": student, "protocol": "https", "domain": "trilha.app",
            "reset_path": "/conta/senha/redefinir/MQ/exemplo-de-token/",
        },
    ))
    emails.append((
        "confirmacao-email-escola", "Confirmação de email da escola",
        "Confirme seu email na TRILHA", "accounts/email_confirmation.html",
        {"user": coordinator, "token": "exemplo-de-token"},
    ))
    return emails


def collect_emails():
    result = []
    for slug, title, subject, template, context in email_catalog():
        html = render_to_string(template, context)
        result.append({
            "slug": slug, "title": title, "subject": subject, "template": template,
            "path": str(save_html(f"email-{slug}", html)),
        })
    return result


def shoot(playwright, items, out_dir, prefix, widths, clip_card=False):
    browser = playwright.chromium.launch()
    for item in items:
        for width in widths:
            height = 1000 if width >= 1000 else 844
            context = browser.new_context(viewport={"width": width, "height": height}, locale="pt-BR")
            page = context.new_page()
            page.goto(Path(item["path"]).as_uri(), wait_until="networkidle")
            page.wait_for_timeout(200)
            out_dir.mkdir(parents=True, exist_ok=True)
            target = out_dir / f"{prefix}-{item['slug']}-{width}.png"
            card = page.locator("table").first
            if clip_card and card.count():
                box = card.bounding_box()
                margin = 28
                page.screenshot(path=str(target), clip={
                    "x": max(box["x"] - margin, 0),
                    "y": max(box["y"] - margin, 0),
                    "width": min(box["width"] + margin * 2, width),
                    "height": box["height"] + margin * 2,
                })
            else:
                page.screenshot(path=str(target), full_page=True)
            item.setdefault("files", []).append(str(target.relative_to(ROOT)))
            context.close()
            print(f"captura {target.name}")
    browser.close()


def main():
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    widths = [int(only)] if only else [1440, 390]
    install_preview_routes()
    errors = collect_error_pages()
    emails = collect_emails()
    with sync_playwright() as playwright:
        shoot(playwright, errors, OUT_ERRORS, "erro", widths)
        shoot(playwright, emails, OUT_EMAILS, "email", widths, clip_card=True)
    (OUT / "erros.json").write_text(json.dumps(errors, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "emails.json").write_text(json.dumps(emails, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(errors)} páginas de erro e {len(emails)} emails capturados em {widths}.")


if __name__ == "__main__":
    main()
