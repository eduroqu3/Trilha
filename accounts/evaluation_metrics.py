from datetime import date

from django.db.models import Avg, Count, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from .cycle_config import active_catalog_questions, questions_for_period
from .models import (
    AnonymousAnswer,
    AnonymousAnswerSheet,
    AnonymousComment,
    CoordinatorRating,
    Enrollment,
    EvaluationPeriod,
    EvaluationPeriodQuestion,
    EvaluationQuestion,
    School,
    User,
)

MINIMUM_DISCLOSURE_COUNT = 5
RELEVANT_CHANGE = 0.1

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


def _school_count(queryset, relation):
    return (
        queryset.filter(**{relation: OuterRef("pk")})
        .order_by()
        .values(relation)
        .annotate(total=Count("pk"))
        .values("total")
    )


def school_dashboard_counts(school):
    """Períodos, pessoas e comentários pendentes do painel em uma só consulta."""
    periods = _school_count(EvaluationPeriod.objects, "school")
    people = _school_count(User.objects, "school")
    pending = _school_count(
        AnonymousComment.objects.filter(status=AnonymousComment.Status.PENDING),
        "evaluation__period__school",
    )
    row = (
        School.objects.filter(pk=school.pk)
        .annotate(
            periods_total=Coalesce(Subquery(periods, output_field=IntegerField()), 0),
            people_total=Coalesce(Subquery(people, output_field=IntegerField()), 0),
            pending_total=Coalesce(Subquery(pending, output_field=IntegerField()), 0),
        )
        .values("periods_total", "people_total", "pending_total")
        .first()
    )
    if row is None:
        return 0, 0, 0
    return row["periods_total"], row["people_total"], row["pending_total"]


def _empty_group(response_count=0):
    return {
        "released": False,
        "response_count": response_count,
        "questions": [],
        "general": {"released": False, "average": None, "count": 0, "distribution": []},
        "distribution": [],
    }


def _build_question_metrics(grouped):
    by_question = {}
    for row in grouped:
        question = by_question.setdefault(row["question_id"], {
            "id": row["question_id"],
            "text": row["question__text"],
            "is_general": row["question__is_general"],
            "count": 0,
            "total": 0,
            "distribution": [],
        })
        question["count"] += row["count"]
        question["total"] += row["score"] * row["count"]
        question["distribution"].append({"score": row["score"], "count": row["count"]})

    questions = []
    for question in by_question.values():
        if question["count"] < MINIMUM_DISCLOSURE_COUNT:
            questions.append({
                "id": question["id"],
                "text": question["text"],
                "is_general": question["is_general"],
                "released": False,
            })
            continue
        counts = {score: 0 for score in range(1, 6)}
        for item in question["distribution"]:
            if item["score"] in counts:
                counts[item["score"]] = item["count"]
        questions.append({
            "id": question["id"],
            "text": question["text"],
            "is_general": question["is_general"],
            "released": True,
            "count": question["count"],
            "average": round(question["total"] / question["count"], 2),
            "distribution": [{"score": score, "count": counts[score]} for score in range(1, 6)],
            "max": max(counts.values()),
        })
    return questions


def _general_summary(questions):
    general = next((question for question in questions if question["is_general"]), None)
    if general and general.get("released"):
        return {
            "released": True,
            "average": general["average"],
            "count": general["count"],
            "distribution": general["distribution"],
        }
    return {"released": False, "average": None, "count": 0, "distribution": []}


def evaluation_metrics(evaluation):
    response_count = evaluation.answer_sheets.count()
    if response_count < MINIMUM_DISCLOSURE_COUNT:
        return _empty_group(response_count)
    question_ids = [question.pk for question in questions_for_period(evaluation.period)]
    grouped = AnonymousAnswer.objects.filter(
        sheet__evaluation=evaluation,
        question_id__in=question_ids,
        score__isnull=False,
    ).values("question_id", "question__text", "question__is_general", "score").annotate(
        count=Count("id")
    ).order_by("question__position", "question__id", "score")
    questions = _build_question_metrics(grouped)
    return {
        "released": True,
        "response_count": response_count,
        "questions": questions,
        "general": _general_summary(questions),
        "distribution": _general_summary(questions)["distribution"],
    }


def evaluation_is_released(evaluation):
    """Diz se o recorte pode ser divulgado usando uma única consulta."""
    return evaluation.answer_sheets.count() >= MINIMUM_DISCLOSURE_COUNT


def group_metrics(evaluations, questions=None):
    """Agrega respostas de vários vínculos sem expor recortes pequenos."""
    evaluations = list(evaluations)
    if not evaluations:
        return _empty_group()
    response_count = AnonymousAnswerSheet.objects.filter(evaluation__in=evaluations).count()
    if response_count < MINIMUM_DISCLOSURE_COUNT:
        return _empty_group(response_count)
    query = AnonymousAnswer.objects.filter(
        sheet__evaluation__in=evaluations,
        score__isnull=False,
    )
    if questions is not None:
        query = query.filter(question__in=questions)
    grouped = query.values(
        "question_id", "question__text", "question__is_general", "score"
    ).annotate(count=Count("id")).order_by("question__position", "question__id", "score")
    question_metrics = _build_question_metrics(grouped)
    general = _general_summary(question_metrics)
    return {
        "released": any(question.get("released") for question in question_metrics),
        "response_count": response_count,
        "questions": question_metrics,
        "general": general,
        "distribution": general["distribution"],
    }


def answers_cache(evaluations):
    """Carrega contagens e respostas de várias avaliações em duas consultas.

    As telas que cruzam ciclos, recortes e dimensões usam este cache para
    substituir dezenas de consultas repetidas por agregações em memória.
    """
    evaluation_ids = [evaluation.pk for evaluation in evaluations]
    if not evaluation_ids:
        return {"response_counts": {}, "rows": []}
    response_counts = dict(
        AnonymousAnswerSheet.objects.filter(evaluation_id__in=evaluation_ids)
        .values_list("evaluation_id")
        .annotate(count=Count("id"))
    )
    rows = list(
        AnonymousAnswer.objects.filter(
            sheet__evaluation_id__in=evaluation_ids,
            score__isnull=False,
        )
        .values(
            "sheet__evaluation_id",
            "question_id",
            "question__text",
            "question__is_general",
            "score",
        )
        .annotate(count=Count("id"))
        .order_by("question__position", "question__id", "score")
    )
    return {"response_counts": response_counts, "rows": rows}


def metrics_from_cache(cache, evaluations, question_ids=None):
    """Mesmas regras de ``group_metrics``, sem novas consultas ao banco."""
    evaluations = list(evaluations)
    if not evaluations:
        return _empty_group()
    ids = {evaluation.pk for evaluation in evaluations}
    response_count = sum(cache["response_counts"].get(pk, 0) for pk in ids)
    if response_count < MINIMUM_DISCLOSURE_COUNT:
        return _empty_group(response_count)
    allowed = set(question_ids) if question_ids is not None else None
    rows = [
        row
        for row in cache["rows"]
        if row["sheet__evaluation_id"] in ids
        and (allowed is None or row["question_id"] in allowed)
    ]
    question_metrics = _build_question_metrics(rows)
    general = _general_summary(question_metrics)
    return {
        "released": any(question.get("released") for question in question_metrics),
        "response_count": response_count,
        "questions": question_metrics,
        "general": general,
        "distribution": general["distribution"],
    }


def enrollments_for(evaluations):
    """Matrículas por turma em uma única consulta."""
    classroom_ids = {
        evaluation.teaching_assignment.classroom_id for evaluation in evaluations
    }
    enrollments_by_classroom = {}
    if classroom_ids:
        for classroom_id, student_id in (
            Enrollment.objects.filter(classroom_id__in=classroom_ids)
            .values_list("classroom_id", "student_id")
            .distinct()
        ):
            enrollments_by_classroom.setdefault(classroom_id, set()).add(student_id)
    return enrollments_by_classroom


def participation_metrics(evaluations, response_count=None, enrollments_by_classroom=None):
    """Participação agregada, sem identificar quem respondeu ou deixou de responder."""
    evaluations = list(evaluations)
    if response_count is None:
        response_count = AnonymousAnswerSheet.objects.filter(evaluation__in=evaluations).count()
    if enrollments_by_classroom is None:
        enrollments_by_classroom = enrollments_for(evaluations)
    enrolled_count = len(
        {student_id for students in enrollments_by_classroom.values() for student_id in students}
    )
    possible_responses = sum(
        len(enrollments_by_classroom.get(evaluation.teaching_assignment.classroom_id, ()))
        for evaluation in evaluations
    )
    rate = None
    denominator_reliable = possible_responses >= MINIMUM_DISCLOSURE_COUNT
    if response_count >= MINIMUM_DISCLOSURE_COUNT and denominator_reliable:
        rate = round(min(response_count * 100 / possible_responses, 100), 1)
    return {
        "released": response_count >= MINIMUM_DISCLOSURE_COUNT,
        "response_count": response_count,
        "enrolled_count": enrolled_count,
        "possible_responses": possible_responses,
        "rate": rate,
        "denominator_reliable": denominator_reliable,
    }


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
    monthly = list(ratings.values("month").annotate(count=Count("id"), average=Avg("score")).order_by("month"))
    total_count = sum(row["count"] for row in monthly)
    weighted_total = sum(row["average"] * row["count"] for row in monthly)
    released = total_count >= MINIMUM_DISCLOSURE_COUNT
    visible_months = [
        {"month": row["month"], "count": row["count"], "average": round(row["average"], 2)}
        for row in monthly if row["count"] >= MINIMUM_DISCLOSURE_COUNT
    ]
    return {
        "released": released,
        "count": total_count,
        "average": round(weighted_total / total_count, 2) if released else None,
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


def question_keys_by_period(periods):
    """Chaves do questionário de vários ciclos em uma única consulta."""
    periods = list(periods)
    keys = {period.pk: [] for period in periods}
    if keys:
        for period_id, key in (
            EvaluationPeriodQuestion.objects.filter(period_id__in=list(keys))
            .order_by("position", "id")
            .values_list("period_id", "question__key")
        ):
            keys[period_id].append(key)
    fallback = None
    result = {}
    for period_id, selected in keys.items():
        if selected:
            result[period_id] = tuple(sorted(selected))
        else:
            if fallback is None:
                fallback = tuple(
                    sorted(active_catalog_questions().values_list("key", flat=True))
                )
            result[period_id] = fallback
    return result


def question_ids_by_period(periods):
    """Ids das perguntas efetivas de vários ciclos em uma única consulta."""
    periods = list(periods)
    ids = {period.pk: [] for period in periods}
    if ids:
        for period_id, question_id in (
            EvaluationPeriodQuestion.objects.filter(period_id__in=list(ids))
            .order_by("position", "id")
            .values_list("period_id", "question_id")
        ):
            ids[period_id].append(question_id)
    fallback = None
    result = {}
    for period_id, selected in ids.items():
        if selected:
            result[period_id] = selected
        else:
            if fallback is None:
                fallback = list(active_catalog_questions().values_list("pk", flat=True))
            result[period_id] = fallback
    return result


def equivalence_key(period, keys=None):
    """Perguntas e escala que precisam coincidir para uma comparação válida."""
    if keys is not None:
        return keys[period.pk]
    return tuple(sorted(question.key for question in questions_for_period(period)))


def comparable_periods(period, limit=6, periods=None):
    """Ciclos encerrados, anteriores e com o mesmo questionário."""
    if periods is None:
        candidates = list(
            period.__class__.objects.filter(
                school_id=period.school_id,
                is_published=True,
                ends_on__lt=period.starts_on,
            )
            .order_by("-ends_on", "-pk")
        )
    else:
        candidates = [
            item
            for item in periods
            if item.pk != period.pk and item.is_published and item.ends_on < period.starts_on
        ]
        candidates.sort(key=lambda item: (item.ends_on, item.pk), reverse=True)
    if not candidates:
        return []
    keys = question_keys_by_period([period] + candidates)
    key = keys[period.pk]
    comparable = [candidate for candidate in candidates if keys[candidate.pk] == key]
    return comparable[:limit]


def previous_comparable_period(period):
    comparable = comparable_periods(period, limit=1)
    return comparable[0] if comparable else None


def change_signal(delta):
    if delta is None:
        return "sem comparação disponível"
    if delta >= RELEVANT_CHANGE:
        return "maior"
    if delta <= -RELEVANT_CHANGE:
        return "menor"
    return "sem mudança relevante"


def comparison_metrics(current, previous):
    """Compara a pergunta geral de dois ciclos, sem sugerir causalidade."""
    if not current or not previous:
        return {
            "valid": False,
            "reason": "Não há um ciclo encerrado equivalente anterior para comparar.",
        }
    if equivalence_key(current) != equivalence_key(previous):
        return {
            "valid": False,
            "reason": "Os ciclos usam perguntas ou escalas diferentes e não são equivalentes.",
        }
    current_metrics = group_metrics(current.teacher_evaluations.all())
    previous_metrics = group_metrics(previous.teacher_evaluations.all())
    if not current_metrics["general"]["released"] or not previous_metrics["general"]["released"]:
        return {
            "valid": False,
            "reason": "Um dos ciclos não reúne o mínimo de cinco respostas para divulgação segura.",
        }
    current_average = current_metrics["general"]["average"]
    previous_average = previous_metrics["general"]["average"]
    delta = round(current_average - previous_average, 2)
    return {
        "valid": True,
        "current": {
            "period": current,
            "average": current_average,
            "count": current_metrics["general"]["count"],
        },
        "previous": {
            "period": previous,
            "average": previous_average,
            "count": previous_metrics["general"]["count"],
        },
        "delta": delta,
        "signal": change_signal(delta),
    }


def line_chart_series(periods, field="general"):
    """Série de médias gerais para gráfico de linhas, somente com amostra liberada."""
    series = []
    for period in periods:
        metrics = group_metrics(period.teacher_evaluations.all())
        general = metrics["general"]
        if general["released"]:
            series.append({
                "period": period,
                "value": general["average"],
                "count": general["count"],
            })
    return series


def svg_line_chart(series, width=360, height=150, padding=26):
    """Coordenadas prontas para um SVG acessível (com tabela alternativa na tela)."""
    if not series:
        return {"points": [], "width": width, "height": height, "padding": padding}
    values = [item["value"] for item in series]
    minimum = min(1, min(values) - 0.2)
    maximum = max(5, max(values) + 0.2)
    span = maximum - minimum or 1
    usable_width = width - padding * 2
    usable_height = height - padding * 2
    points = []
    for index, item in enumerate(series):
        x = padding + (usable_width * index / max(1, len(series) - 1))
        y = padding + usable_height * (1 - (item["value"] - minimum) / span)
        points.append({**item, "x": round(x, 1), "y": round(y, 1)})
    return {
        "points": points,
        "polyline": " ".join(f"{point['x']},{point['y']}" for point in points),
        "width": width,
        "height": height,
        "padding": padding,
        "min": minimum,
        "max": maximum,
    }
