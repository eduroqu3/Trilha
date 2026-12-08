"""Views da atividade isolada de apresentação por QR Code (exceção aditiva)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from . import presentation as activity
from .admin_views import _require_admin
from .evaluation_metrics import MINIMUM_DISCLOSURE_COUNT
from .models import EvaluationPeriod, School, TeacherEvaluation
from .utils import log_event

TOKEN_SESSION_KEY = "trilha_apresentacao_token"
SCALE_OPTIONS = (
    {"value": 1, "label": "Nenhuma vez"},
    {"value": 2, "label": "Raramente"},
    {"value": 3, "label": "Algumas vezes"},
    {"value": 4, "label": "Frequentemente"},
    {"value": 5, "label": "Muitas vezes"},
)


def _require_superuser(request):
    """Somente o superuser (também reconhecido no modo demonstrativo)."""
    admin = _require_admin(request)
    if not admin.is_superuser:
        raise Http404
    return admin


def _remember_token(request, state, token):
    request.session[TOKEN_SESSION_KEY] = {
        "sessao": state.get("session_id"),
        "token": token,
    }


def _remembered_token(request, state):
    stored = request.session.get(TOKEN_SESSION_KEY) or {}
    if isinstance(stored, dict) and stored.get("sessao") == state.get("session_id"):
        return stored.get("token")
    return state.get("token")


def _state_objects(state, schools=None):
    """Escola, ciclo e vínculo registrados na sessão, sempre revalidados."""
    school = None
    if schools is not None:
        school = next(
            (item for item in schools if item.pk == state.get("school_id")), None
        )
    else:
        school = School.objects.filter(pk=state.get("school_id")).first()
    period = EvaluationPeriod.objects.filter(
        pk=state.get("period_id"), school_id=state.get("school_id")
    ).first()
    evaluation = (
        TeacherEvaluation.objects.select_related(
            "period__school",
            "teaching_assignment__teacher",
            "teaching_assignment__classroom",
            "teaching_assignment__subject",
        )
        .filter(pk=state.get("evaluation_id"), period_id=state.get("period_id"))
        .first()
    )
    if not (school and period and evaluation and activity.is_demo_school(school)):
        return None, None, None
    return school, period, evaluation


@login_required
@require_http_methods(["GET"])
def presentation_panel_view(request):
    admin = _require_superuser(request)
    state = activity.load_state()
    status = activity.state_status(state)

    schools = list(activity.demo_schools())
    session_school, session_period, session_evaluation = _state_objects(state, schools)
    selected_school = None
    selected_period = None
    evaluations = []
    school_id = request.GET.get("escola") or (schools[0].pk if schools else None)
    if str(school_id).isdigit():
        selected_school = next(
            (school for school in schools if str(school.pk) == str(school_id)), None
        )
    periods = list(activity.demo_periods(selected_school)) if selected_school else []
    period_id = request.GET.get("ciclo")
    if str(period_id).isdigit():
        selected_period = next(
            (period for period in periods if str(period.pk) == str(period_id)), None
        )
    if selected_period is None and periods:
        selected_period = next(
            (period for period in periods if period.is_open), periods[0]
        )
    if selected_school and selected_period:
        evaluations = list(activity.demo_evaluations(selected_school, selected_period))

    token = _remembered_token(request, state) if status["key"] == "open" else None
    base_url = activity.public_base_url(request)
    join_url = f"{base_url}{activity.join_path(token)}" if base_url and token else None
    qr_svg = activity.qr_svg(join_url) if join_url else None
    expires_at = None
    if state.get("expires_at"):
        expires_at = activity.state_datetime(state["expires_at"])
    seconds_left = (
        max(int((expires_at - timezone.now()).total_seconds()), 0) if expires_at else 0
    )

    return render(
        request,
        "accounts/presentation_panel.html",
        {
            "status": status,
            "state": state,
            "session_school": session_school,
            "session_period": session_period,
            "session_evaluation": session_evaluation,
            "schools": schools,
            "selected_school": selected_school,
            "periods": periods,
            "selected_period": selected_period,
            "evaluations": evaluations,
            "join_url": join_url,
            "qr_svg": qr_svg,
            "base_url": base_url,
            "expires_at": expires_at,
            "seconds_left": seconds_left,
            "metrics": activity.metrics_for(session_evaluation) if session_evaluation else None,
            "question": activity.demo_question(session_evaluation)
            if session_evaluation
            else None,
            "participant_total": activity.participant_count(session_evaluation)
            if session_evaluation
            else 0,
            "minimum": MINIMUM_DISCLOSURE_COUNT,
            "limit": state.get("limit") or activity.MAX_PARTICIPANTS,
            "live": request.GET.get("ao-vivo") == "1",
            "is_superuser": admin.is_superuser,
        },
    )


@login_required
@require_POST
def presentation_open_view(request):
    admin = _require_superuser(request)
    school = get_object_or_404(School, pk=request.POST.get("escola") or 0)
    period = get_object_or_404(EvaluationPeriod, pk=request.POST.get("ciclo") or 0)
    evaluation = get_object_or_404(
        TeacherEvaluation.objects.select_related(
            "period__school",
            "teaching_assignment__teacher",
            "teaching_assignment__classroom",
            "teaching_assignment__subject",
        ),
        pk=request.POST.get("vinculo") or 0,
    )
    try:
        state, token = activity.open_activity(
            admin=admin, school=school, period=period, evaluation=evaluation
        )
    except activity.PresentationError as error:
        messages.error(request, str(error))
        return redirect("accounts:presentation_panel")
    _remember_token(request, state, token)
    log_event(
        "presentation_activity_opened",
        actor=admin,
        object_type="presentation_session",
        object_id=state["session_id"],
    )
    messages.success(
        request,
        "Sessão de apresentação aberta. Projete o QR Code; o link expira automaticamente.",
    )
    return redirect("accounts:presentation_panel")


@login_required
@require_POST
def presentation_close_view(request):
    admin = _require_superuser(request)
    state = activity.load_state()
    try:
        closed = activity.close_activity(state)
    except activity.PresentationError as error:
        messages.error(request, str(error))
        return redirect("accounts:presentation_panel")
    request.session.pop(TOKEN_SESSION_KEY, None)
    log_event(
        "presentation_activity_closed",
        actor=admin,
        object_type="presentation_session",
        object_id=closed.get("session_id", ""),
    )
    messages.success(request, "Sessão encerrada. Novos envios estão bloqueados.")
    return redirect("accounts:presentation_panel")


@login_required
@require_POST
def presentation_rotate_view(request):
    admin = _require_superuser(request)
    state = activity.load_state()
    try:
        state, token = activity.rotate_token(state)
    except activity.PresentationError as error:
        messages.error(request, str(error))
        return redirect("accounts:presentation_panel")
    _remember_token(request, state, token)
    log_event(
        "presentation_token_rotated",
        actor=admin,
        object_type="presentation_session",
        object_id=state.get("session_id", ""),
    )
    messages.success(request, "Novo QR Code gerado. O link anterior deixou de funcionar.")
    return redirect("accounts:presentation_panel")


@login_required
@require_POST
def presentation_cleanup_view(request):
    admin = _require_superuser(request)
    state = activity.load_state()
    _, _, evaluation = _state_objects(state)
    if evaluation is None:
        messages.error(request, "Não há avaliação de demonstração para limpar.")
        return redirect("accounts:presentation_panel")
    result = activity.cleanup_participants(evaluation)
    log_event(
        "presentation_cleanup",
        actor=admin,
        object_type="presentation_session",
        object_id=state.get("session_id", ""),
    )
    messages.success(
        request,
        "Registros temporários removidos: "
        f"{result['participacoes']} participação(ões), "
        f"{result['respostas']} conjunto(s) anônimo(s) e "
        f"{result['participantes']} conta(s) pseudônima(s).",
    )
    return redirect("accounts:presentation_panel")


def _closed_page(request, reason, status=410):
    return render(
        request,
        "accounts/presentation_join.html",
        {"closed": True, "reason": reason},
        status=status,
    )


def _active_evaluation(state):
    evaluation = (
        TeacherEvaluation.objects.select_related(
            "period__school",
            "teaching_assignment__teacher",
            "teaching_assignment__classroom",
            "teaching_assignment__subject",
        )
        .filter(pk=state.get("evaluation_id"))
        .first()
    )
    if evaluation is None:
        return None
    if (
        evaluation.period_id != state.get("period_id")
        or evaluation.period.school_id != state.get("school_id")
        or not activity.is_demo_school(evaluation.period.school)
    ):
        return None
    return evaluation


def presentation_join_view(request, token):
    """Entrada pública: aviso curto, escala única e confirmação individual."""
    state = activity.load_state()
    valid, reason = activity.validate_token(state, token)
    if not valid:
        return _closed_page(request, reason)
    evaluation = _active_evaluation(state)
    if evaluation is None:
        return _closed_page(request, "O link desta atividade não está mais disponível.")
    if not evaluation.period.is_open:
        return _closed_page(request, "O ciclo deste exemplo está fora do período de abertura.")
    question = activity.demo_question(evaluation)
    if question is None:
        return _closed_page(request, "Este exemplo não tem uma pergunta configurada.")

    participant = activity.participant_for(request, evaluation, state)
    answered = activity.already_answered(participant, evaluation)
    error = ""
    limit = int(state.get("limit") or activity.MAX_PARTICIPANTS)

    if request.method == "POST" and not answered:
        score = (request.POST.get("score") or "").strip()
        if score not in {"1", "2", "3", "4", "5"}:
            error = "Escolha uma nota de 1 a 5 para continuar."
        else:
            fresh = activity.load_state()
            still_valid, fresh_reason = activity.validate_token(fresh, token)
            if not still_valid or fresh.get("session_id") != state.get("session_id"):
                return _closed_page(request, fresh_reason or reason)
            if activity.participant_count(evaluation) >= limit:
                return _closed_page(
                    request, "O limite de participantes desta atividade foi alcançado."
                )
            try:
                activity.register_answer(
                    participant=participant,
                    evaluation=evaluation,
                    question=question,
                    score=int(score),
                )
            except IntegrityError:
                pass
            return redirect(activity.join_path(token))
    elif request.method != "GET" and request.method != "POST":
        raise Http404

    return render(
        request,
        "accounts/presentation_join.html",
        {
            "closed": False,
            "answered": answered,
            "error": error,
            "question": question,
            "evaluation": evaluation,
            "metrics": activity.metrics_for(evaluation) if answered else None,
            "minimum": MINIMUM_DISCLOSURE_COUNT,
            "participant_total": activity.participant_count(evaluation),
            "limit": limit,
            "token": token,
            "scale_options": SCALE_OPTIONS,
        },
    )
