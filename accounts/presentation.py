"""Atividade isolada de apresentação por QR Code.

Esta é uma exceção aditiva usada somente durante a apresentação do TCC: o
superuser abre uma sessão curta sobre uma escola, um ciclo e um vínculo
docente fictícios e o público responde uma única escala de 1 a 5. Nada aqui
faz parte dos fluxos regulares do produto.

Decisões de implementação:

* Nenhuma migration foi necessária: o estado efêmero da sessão (escola, ciclo,
  vínculo, token e datas) é guardado numa linha dedicada da tabela de sessões
  do Django, que já existe no schema publicado.
* O token é aleatório (``secrets.token_urlsafe``), de curta duração e só vale
  enquanto o superuser mantém a sessão aberta.
* Cada navegador recebe uma conta pseudônima temporária, sem senha utilizável,
  com email técnico não entregável. A participação é registrada separadamente
  do conteúdo anônimo, como no fluxo regular do produto.
"""

import secrets
import uuid
from datetime import timedelta
from hashlib import sha256

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .evaluation_metrics import evaluation_metrics
from .models import (
    AnonymousAnswer,
    AnonymousAnswerSheet,
    Enrollment,
    EvaluationParticipation,
    EvaluationPeriod,
    EvaluationPeriodQuestion,
    School,
    TeacherEvaluation,
    User,
)

DEMO_SCHOOL_SLUG_PREFIX = "apresentacao"
PARTICIPANT_EMAIL_DOMAIN = "apresentacao.invalid"
PARTICIPANT_SESSION_KEY = "trilha_apresentacao_participante"
TOKEN_TTL_MINUTES = 20
MAX_PARTICIPANTS = 200

_STATE_KEY = "trilha-apresentacao-atividade"
_STATE_TTL = timedelta(days=7)


class PresentationError(Exception):
    """Falha de validação exibida como mensagem amigável para o superuser."""


# ---------------------------------------------------------------------------
# Seleção restrita a dados fictícios
# ---------------------------------------------------------------------------


def demo_schools():
    """Somente escolas dedicadas à apresentação (prefixo de slug reservado)."""
    return (
        School.objects.filter(
            slug__startswith=DEMO_SCHOOL_SLUG_PREFIX,
            deleted_at__isnull=True,
            is_active=True,
            approval_status=School.ApprovalStatus.APPROVED,
        )
        .order_by("name")
    )


def is_demo_school(school):
    return bool(school and str(school.slug or "").startswith(DEMO_SCHOOL_SLUG_PREFIX))


def demo_periods(school):
    if not is_demo_school(school):
        return EvaluationPeriod.objects.none()
    return EvaluationPeriod.objects.filter(school=school, is_published=True).order_by(
        "-starts_on", "-pk"
    )


def demo_evaluations(school, period=None):
    if not is_demo_school(school):
        return TeacherEvaluation.objects.none()
    evaluations = TeacherEvaluation.objects.filter(
        period__school=school,
        teaching_assignment__classroom__school=school,
        teaching_assignment__teacher__school=school,
        teaching_assignment__subject__school=school,
    ).select_related(
        "period",
        "teaching_assignment__teacher",
        "teaching_assignment__classroom",
        "teaching_assignment__subject",
    )
    if period is not None:
        evaluations = evaluations.filter(period=period)
    return evaluations.order_by(
        "teaching_assignment__classroom__name",
        "teaching_assignment__subject__name",
    )


def demo_question(evaluation):
    """A pergunta única do exemplo, definida no seed da apresentação."""
    selections = list(
        EvaluationPeriodQuestion.objects.filter(period=evaluation.period)
        .select_related("question")
        .order_by("position", "id")[:2]
    )
    if len(selections) != 1:
        return None
    return selections[0].question


def validate_selection(*, school, period, evaluation):
    """Confere no servidor escola, ciclo e vínculo antes de qualquer abertura."""
    if not is_demo_school(school):
        raise PresentationError("Escolha uma escola dedicada à apresentação.")
    if period.school_id != school.pk:
        raise PresentationError("O ciclo escolhido não pertence à escola selecionada.")
    if not period.is_published:
        raise PresentationError("O ciclo escolhido não está publicado.")
    if not period.is_open:
        raise PresentationError(
            "O ciclo escolhido está fora do período de abertura configurado."
        )
    if evaluation.period_id != period.pk:
        raise PresentationError("O vínculo escolhido não pertence ao ciclo selecionado.")
    assignment = evaluation.teaching_assignment
    if assignment.classroom.school_id != school.pk or assignment.teacher.school_id != school.pk:
        raise PresentationError("O vínculo escolhido não pertence à escola selecionada.")
    if demo_question(evaluation) is None:
        raise PresentationError(
            "O ciclo de demonstração precisa de exatamente uma pergunta de escala."
        )
    return evaluation


# ---------------------------------------------------------------------------
# Estado efêmero (tabela de sessões do Django, sem migration)
# ---------------------------------------------------------------------------


def _codec():
    """Instância sem chave, usada apenas para (de)codificar com assinatura."""
    return SessionStore()


def load_state():
    from django.contrib.sessions.models import Session

    row = Session.objects.filter(session_key=_STATE_KEY).first()
    if row is None:
        return {}
    try:
        data = _codec().decode(row.session_data)
    except Exception:  # assinatura inválida ou sessão corrompida
        return {}
    return data if isinstance(data, dict) else {}


def save_state(state):
    from django.contrib.sessions.models import Session

    if not state:
        Session.objects.filter(session_key=_STATE_KEY).delete()
        return
    Session.objects.update_or_create(
        session_key=_STATE_KEY,
        defaults={
            "session_data": _codec().encode(state),
            "expire_date": timezone.now() + _STATE_TTL,
        },
    )


def _iso(value):
    return value.isoformat() if value else None


def _parse(value):
    if not value:
        return None
    parsed = parse_datetime(value)
    if parsed is None:
        return None
    return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)


def state_status(state):
    if not state or not state.get("session_id"):
        return {"key": "empty", "label": "Nenhuma sessão aberta"}
    if state.get("closed_at"):
        return {"key": "closed", "label": "Encerrada"}
    if timezone.now() >= (_parse(state.get("expires_at")) or timezone.now()):
        return {"key": "expired", "label": "Expirada"}
    return {"key": "open", "label": "Aberta"}


def open_activity(*, admin, school, period, evaluation, ttl_minutes=TOKEN_TTL_MINUTES):
    validate_selection(school=school, period=period, evaluation=evaluation)
    now = timezone.now()
    token = secrets.token_urlsafe(32)
    state = {
        "session_id": uuid.uuid4().hex,
        "school_id": school.pk,
        "period_id": period.pk,
        "evaluation_id": evaluation.pk,
        "token": token,
        "token_hash": sha256(token.encode()).hexdigest(),
        "opened_at": _iso(now),
        "expires_at": _iso(now + timedelta(minutes=int(ttl_minutes))),
        "closed_at": None,
        "opened_by": admin.pk,
        "limit": MAX_PARTICIPANTS,
    }
    save_state(state)
    return state, token


def rotate_token(state):
    if state_status(state)["key"] != "open":
        raise PresentationError("Abra a sessão antes de gerar um novo QR Code.")
    token = secrets.token_urlsafe(32)
    state = {
        **state,
        "token": token,
        "token_hash": sha256(token.encode()).hexdigest(),
    }
    save_state(state)
    return state, token


def close_activity(state):
    if not state.get("session_id"):
        raise PresentationError("Não há sessão aberta para encerrar.")
    state = {**state, "closed_at": _iso(timezone.now()), "token": "", "token_hash": ""}
    save_state(state)
    return state


def state_datetime(value):
    """Converte a data ISO guardada no estado de volta para ``datetime``."""
    return _parse(value)


def clear_activity():
    from django.contrib.sessions.models import Session

    Session.objects.filter(session_key=_STATE_KEY).delete()


def validate_token(state, token):
    """Devolve ``(True, "")`` somente para um token válido de sessão aberta."""
    if not token or not state.get("token_hash"):
        return False, "O link desta atividade não está mais disponível."
    if not secrets.compare_digest(sha256(token.encode()).hexdigest(), state["token_hash"]):
        return False, "O link desta atividade não está mais disponível."
    status = state_status(state)["key"]
    if status == "closed":
        return False, "A atividade foi encerrada pelo apresentador. Obrigado por participar."
    if status == "expired":
        return False, "O tempo desta atividade terminou. Peça um novo QR Code ao apresentador."
    if status != "open":
        return False, "O link desta atividade não está mais disponível."
    return True, ""


# ---------------------------------------------------------------------------
# Participante pseudônimo
# ---------------------------------------------------------------------------


def participant_count(evaluation):
    return EvaluationParticipation.objects.filter(evaluation=evaluation).count()


def participant_for(request, evaluation, state=None):
    """Conta pseudônima da sessão do navegador (uma por navegador)."""
    stored = request.session.get(PARTICIPANT_SESSION_KEY) or {}
    state = state if state is not None else load_state()
    if (
        isinstance(stored, dict)
        and stored.get("sessao") == state.get("session_id")
        and stored.get("avaliacao") == evaluation.pk
        and stored.get("usuario")
    ):
        participant = User.objects.filter(
            pk=stored["usuario"],
            role=User.Role.STUDENT,
            school_id=evaluation.period.school_id,
        ).first()
        if participant:
            return participant
    participant = User(
        email=f"participante-{uuid.uuid4().hex}@{PARTICIPANT_EMAIL_DOMAIN}",
        first_name="Participante",
        last_name="da demonstração",
        school_id=evaluation.period.school_id,
        role=User.Role.STUDENT,
        status=User.Status.ACTIVE,
        email_verified=True,
        is_active=True,
    )
    participant.set_unusable_password()
    participant.save()
    Enrollment.objects.get_or_create(
        student=participant,
        classroom_id=evaluation.teaching_assignment.classroom_id,
    )
    request.session[PARTICIPANT_SESSION_KEY] = {
        "sessao": state.get("session_id"),
        "avaliacao": evaluation.pk,
        "usuario": participant.pk,
    }
    return participant


def already_answered(participant, evaluation):
    return EvaluationParticipation.objects.filter(
        student=participant, evaluation=evaluation
    ).exists()


def register_answer(*, participant, evaluation, question, score):
    """Participação e conteúdo anônimo gravados separadamente, como no produto."""
    with transaction.atomic():
        EvaluationParticipation.objects.create(student=participant, evaluation=evaluation)
        sheet = AnonymousAnswerSheet.objects.create(evaluation=evaluation)
        AnonymousAnswer.objects.create(sheet=sheet, question=question, score=int(score))


# ---------------------------------------------------------------------------
# Métricas agregadas (limiar de cinco respostas)
# ---------------------------------------------------------------------------


def metrics_for(evaluation):
    metrics = evaluation_metrics(evaluation)
    general = metrics["general"]
    distribution = general.get("distribution") or []
    total = general.get("count") or 0
    peak = max((item["count"] for item in distribution), default=0)
    bars = [
        {
            "score": item["score"],
            "count": item["count"],
            "height": round(item["count"] * 100 / peak) if peak else 0,
            "share": round(item["count"] * 100 / total) if total else 0,
        }
        for item in distribution
    ]
    return {
        "released": metrics["released"] and general.get("released", False),
        "response_count": metrics["response_count"],
        "average": general.get("average"),
        "bars": bars,
    }


def cleanup_participants(evaluation):
    """Remove somente os registros temporários da demonstração desta avaliação."""
    with transaction.atomic():
        participation_count_ = EvaluationParticipation.objects.filter(
            evaluation=evaluation
        ).delete()[0]
        sheet_count = AnonymousAnswerSheet.objects.filter(evaluation=evaluation).delete()[0]
        participant_count_ = (
            User.objects.filter(
                school_id=evaluation.period.school_id,
                email__endswith=f"@{PARTICIPANT_EMAIL_DOMAIN}",
            ).delete()[0]
        )
    return {
        "participacoes": participation_count_,
        "respostas": sheet_count,
        "participantes": participant_count_,
    }


# ---------------------------------------------------------------------------
# QR Code
# ---------------------------------------------------------------------------


def public_base_url(request=None):
    """Base HTTPS pública. ``http`` e ``127.0.0.1`` nunca geram QR Code."""
    base = str(getattr(settings, "PUBLIC_BASE_URL", "") or "").rstrip("/")
    if base.startswith("https://"):
        return base
    if request is not None and request.is_secure():
        return request.build_absolute_uri("/").rstrip("/")
    return None


def join_path(token):
    return reverse("accounts:presentation_join", args=[token])


def qr_svg(url):
    """SVG do QR Code gerado localmente (sem serviço externo)."""
    import segno

    qr = segno.make(url, error="m")
    scale, border = 10, 4
    width, height = qr.symbol_size(scale=scale, border=border)
    svg = qr.svg_inline(scale=scale, border=border, dark="#000000", light="#ffffff")
    return svg.replace(
        "<svg ", f'<svg viewBox="0 0 {width} {height}" ', 1
    )
