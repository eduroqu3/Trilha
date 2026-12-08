"""Fila de moderação: consulta, paginação e contexto compartilhado.

A tela de moderação mostra um comentário por vez e navega pelas setas. O mesmo
contexto alimenta a página completa e a resposta das ações feitas sem recarregar
a tela, para que as duas rotas nunca divergam.
"""

from django.core.paginator import Paginator
from django.db.models import Count

from .evaluation_metrics import MINIMUM_DISCLOSURE_COUNT
from .models import AnonymousComment, EvaluationPeriod

MODERATION_PAGE_SIZE = 1


def moderation_queryset(school, period_id=""):
    """Comentários pendentes do recorte, do menor recorte liberado ao maior."""
    comments = (
        AnonymousComment.objects.filter(
            evaluation__period__school=school,
            status=AnonymousComment.Status.PENDING,
        )
        .select_related(
            "evaluation__period",
            "evaluation__teaching_assignment__teacher",
            "evaluation__teaching_assignment__classroom",
            "evaluation__teaching_assignment__subject",
        )
        .annotate(response_count=Count("evaluation__answer_sheets", distinct=True))
        .filter(response_count__gte=MINIMUM_DISCLOSURE_COUNT)
        .order_by(
            "evaluation__period__starts_on",
            "evaluation__teaching_assignment__classroom__name",
            "evaluation__teaching_assignment__subject__name",
            "id",
        )
    )
    if str(period_id).isdigit():
        comments = comments.filter(evaluation__period_id=int(period_id))
    return comments


def build_moderation_context(school, period_id="", page="1"):
    """Monta o contexto da fila para uma página, com contagem de pendentes."""
    queryset = moderation_queryset(school, period_id)
    paginator = Paginator(queryset, MODERATION_PAGE_SIZE)
    page_obj = paginator.get_page(page)
    query = f"ciclo={period_id}&" if str(period_id).isdigit() else ""
    return {
        "school": school,
        "comments": page_obj.object_list,
        "page_obj": page_obj,
        "page_size": MODERATION_PAGE_SIZE,
        "querystring": query,
        "periods": EvaluationPeriod.objects.filter(school=school).order_by("-starts_on"),
        "selected_period": str(period_id),
        "pending_count": paginator.count,
    }
