from datetime import date

from django.db.models import Avg, Count, Sum
from django.utils import timezone

from .models import AnonymousAnswer, CoordinatorRating, EvaluationQuestion

MINIMUM_DISCLOSURE_COUNT = 5

DEFAULT_QUESTIONS = (
    ("clarity", "As explicações foram claras.", False),
    ("organization", "As aulas foram bem organizadas.", False),
    ("learning_support", "As atividades apoiaram minha aprendizagem.", False),
    ("communication", "A comunicação sobre as atividades foi compreensível.", False),
    ("overall", "De modo geral, minha experiência com as aulas foi positiva.", True),
)


def ensure_default_questions():
    for position, (key, text, is_general) in enumerate(DEFAULT_QUESTIONS, start=1):
        EvaluationQuestion.objects.get_or_create(
            key=key,
            defaults={"text": text, "position": position, "is_general": is_general},
        )


def evaluation_metrics(evaluation):
    response_count = evaluation.answer_sheets.count()
    if response_count < MINIMUM_DISCLOSURE_COUNT:
        return {"released": False, "response_count": response_count, "questions": []}

    grouped = AnonymousAnswer.objects.filter(
        sheet__evaluation=evaluation, score__isnull=False
    ).values("question_id", "question__text", "question__is_general", "score").annotate(
        count=Count("id")
    ).order_by("question__id", "score")
    by_question = {}
    for row in grouped:
        question = by_question.setdefault(row["question_id"], {
            "text": row["question__text"], "is_general": row["question__is_general"],
            "count": 0, "total": 0, "distribution": [],
        })
        question["count"] += row["count"]
        question["total"] += row["score"] * row["count"]
        question["distribution"].append({"score": row["score"], "count": row["count"]})

    questions = []
    for question in by_question.values():
        if question["count"] < MINIMUM_DISCLOSURE_COUNT:
            questions.append({"text": question["text"], "is_general": question["is_general"], "released": False})
        else:
            counts = {score: 0 for score in range(1, 6)}
            for item in question["distribution"]:
                if item["score"] in counts:
                    counts[item["score"]] = item["count"]
            questions.append({
                "text": question["text"], "is_general": question["is_general"], "released": True,
                "count": question["count"], "average": round(question["total"] / question["count"], 2),
                "distribution": [{"score": score, "count": counts[score]} for score in range(1, 6)],
                "max": max(counts.values()),
            })
    return {"released": True, "response_count": response_count, "questions": questions}


def _month_start(year, month):
    return date(year, month, 1)


def _shift_month(value, months):
    absolute = value.year * 12 + value.month - 1 + months
    return _month_start(absolute // 12, absolute % 12 + 1)


def coordinator_metrics(school, today=None):
    today = today or timezone.localdate()
    current_month = _month_start(today.year, today.month)
    start_month = _shift_month(current_month, -11)
    ratings = CoordinatorRating.objects.filter(
        school=school, month__gte=start_month, month__lte=current_month
    )
    aggregate = ratings.aggregate(count=Count("id"), average=Avg("score"))
    released = aggregate["count"] >= MINIMUM_DISCLOSURE_COUNT
    monthly = list(ratings.values("month").annotate(count=Count("id"), average=Avg("score")).order_by("month"))
    visible_months = [
        {"month": row["month"], "count": row["count"], "average": round(row["average"], 2)}
        for row in monthly if row["count"] >= MINIMUM_DISCLOSURE_COUNT
    ]
    return {
        "released": released,
        "count": aggregate["count"],
        "average": round(aggregate["average"], 2) if released else None,
        "start_month": start_month,
        "end_month": current_month,
        "months": visible_months,
    }


def school_general_metrics(evaluations, today=None):
    """Indicador da escola pela pergunta geral dos recortes já liberados.

    Segue a mesma regra dos indicadores docentes: o recorte entra assim que
    alcança o mínimo de respostas, inclusive enquanto o ciclo está aberto.
    """
    rows = AnonymousAnswer.objects.filter(
        sheet__evaluation__in=evaluations,
        question__is_general=True,
        question__is_active=True,
        score__isnull=False,
    ).values("sheet__evaluation_id").annotate(
        count=Count("id"),
        total=Sum("score"),
    )
    released_responses = 0
    weighted_score = 0
    for row in rows:
        if row["count"] < MINIMUM_DISCLOSURE_COUNT:
            continue
        released_responses += row["count"]
        weighted_score += row["total"]
    return {
        "released": released_responses >= MINIMUM_DISCLOSURE_COUNT,
        "count": released_responses,
        "average": round(weighted_score / released_responses, 2) if released_responses >= MINIMUM_DISCLOSURE_COUNT else None,
    }
