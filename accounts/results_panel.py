"""Painel analítico único de resultados e relatórios.

Concentra as seis leituras do painel (visão geral, perguntas, dimensões,
matriz de calor, vínculos e comparação) em um contexto montado com poucas
consultas: os dados brutos são carregados uma vez e agregados em memória.
Nenhum microdado (resposta individual, estudante ou vínculo de quem respondeu)
sai do servidor; recortes com menos de cinco respostas continuam ocultos.
"""
import math
import unicodedata
from datetime import date

from django.utils import timezone

from .cycle_config import active_catalog_questions, period_status
from .evaluation_metrics import (
    MINIMUM_DISCLOSURE_COUNT,
    answers_cache,
    change_signal,
    coordinator_metrics,
    enrollments_for,
    metrics_from_cache,
    participation_metrics,
    school_general_metrics,
)
from .models import (
    AnonymousComment,
    EvaluationPeriod,
    EvaluationPeriodQuestion,
    TeacherEvaluation,
    User,
)

RESULTS_TABS = (
    ("visao-geral", "Visão geral"),
    ("perguntas", "Perguntas"),
    ("dimensoes", "Dimensões"),
    ("matriz", "Matriz de calor"),
    ("vinculos", "Vínculos"),
    ("comparar", "Comparação"),
)

DIMENSIONS = (
    ("teacher", "Professor"),
    ("subject", "Disciplina"),
    ("classroom", "Turma"),
)

HEAT_MODES = (
    ("average", "Média"),
    ("favorable", "Percentual favorável"),
)

SORTS = (
    ("label", "Nome"),
    ("average", "Média"),
    ("responses", "Respostas"),
    ("favorable", "Favorável"),
)

FAVORABLE_SCORE = 4
LIST_PAGE_SIZE = 8
CHART_PAGE_SIZE = 8


def normalize_text(value):
    text = unicodedata.normalize("NFD", str(value or ""))
    return "".join(char for char in text if unicodedata.category(char) != "Mn").lower().strip()


def _int_or_none(value):
    return int(value) if str(value or "").isdigit() else None


def parse_filters(request, *, teacher_scope=False):
    params = request.GET
    if teacher_scope:
        filters = {
            "turma": params.get("turma", "") if params.get("turma", "").isdigit() else "",
            "disciplina": params.get("disciplina", "") if params.get("disciplina", "").isdigit() else "",
        }
    else:
        filters = {
            "professor": params.get("professor", "") if params.get("professor", "").isdigit() else "",
            "disciplina": params.get("disciplina", "") if params.get("disciplina", "").isdigit() else "",
            "turma": params.get("turma", "") if params.get("turma", "").isdigit() else "",
        }
    return filters


def filter_evaluations(evaluations, filters):
    teacher_id = _int_or_none(filters.get("professor"))
    subject_id = _int_or_none(filters.get("disciplina"))
    classroom_id = _int_or_none(filters.get("turma"))
    return [
        evaluation
        for evaluation in evaluations
        if (teacher_id is None or evaluation.teaching_assignment.teacher_id == teacher_id)
        and (subject_id is None or evaluation.teaching_assignment.subject_id == subject_id)
        and (classroom_id is None or evaluation.teaching_assignment.classroom_id == classroom_id)
    ]


def periods_questions(periods):
    """Perguntas efetivas de vários ciclos em uma única consulta."""
    periods = list(periods)
    mapping = {period.pk: [] for period in periods}
    if mapping:
        for row in (
            EvaluationPeriodQuestion.objects.filter(period_id__in=mapping)
            .select_related("question")
            .order_by("position", "id")
        ):
            mapping[row.period_id].append(row.question)
    fallback = None
    for period in periods:
        if not mapping[period.pk]:
            if fallback is None:
                fallback = list(active_catalog_questions())
            mapping[period.pk] = list(fallback)
        period._questions_cache = mapping[period.pk]
    return mapping


def select_period(periods, raw):
    period = next((item for item in periods if str(item.pk) == str(raw)), None)
    if period is not None:
        return period
    return next((item for item in periods if item.is_open), periods[0] if periods else None)


def comparable_periods(period, periods, questions_by_period, limit=5):
    """Ciclos encerrados, anteriores e com o mesmo questionário."""
    key = tuple(sorted(question.key for question in questions_by_period[period.pk]))
    candidates = [
        item
        for item in periods
        if item.pk != period.pk
        and item.ends_on < period.starts_on
        and tuple(sorted(question.key for question in questions_by_period[item.pk])) == key
    ]
    candidates.sort(key=lambda item: (item.ends_on, item.pk), reverse=True)
    return candidates[:limit]


def group_evaluations(evaluations, dimension):
    groups = {}
    for evaluation in evaluations:
        assignment = evaluation.teaching_assignment
        if dimension == "subject":
            group_id, label = assignment.subject_id, assignment.subject.name
        elif dimension == "classroom":
            group_id, label = assignment.classroom_id, assignment.classroom.name
        else:
            group_id = assignment.teacher_id
            label = assignment.teacher.get_full_name() or assignment.teacher.email
        group = groups.setdefault(
            group_id,
            {"id": group_id, "label": label, "evaluations": []},
        )
        group["evaluations"].append(evaluation)
    return groups


def favorable_percent(question):
    if not question or not question.get("released") or not question.get("count"):
        return None
    favorable = sum(
        item["count"] for item in question["distribution"] if item["score"] >= FAVORABLE_SCORE
    )
    return round(favorable * 100 / question["count"], 1)


def build_question_rows(questions, metrics, previous_metrics=None):
    current = {question.get("id"): question for question in metrics["questions"] if question.get("released")}
    before = {
        question.get("id"): question
        for question in (previous_metrics or {}).get("questions", [])
        if question.get("released")
    }
    rows = []
    for question in questions:
        item = current.get(question.pk)
        previous = before.get(question.pk)
        delta = None
        if item and previous:
            delta = round(item["average"] - previous["average"], 2)
        rows.append({
            "id": question.pk,
            "text": question.text,
            "short_text": question.text if len(question.text) <= 60 else f"{question.text[:57]}...",
            "is_general": question.is_general,
            "released": bool(item),
            "average": item["average"] if item else None,
            "count": item["count"] if item else 0,
            "favorable": favorable_percent(item),
            "distribution": item["distribution"] if item else [],
            "bars": distribution_bars(item["distribution"]) if item else [],
            "previous_average": previous["average"] if previous else None,
            "delta": delta,
            "signal": change_signal(delta) if delta is not None else "",
        })
    return rows


def build_dimension_rows(groups, cache, question_ids, enrollments):
    rows = []
    for group in groups.values():
        metrics = metrics_from_cache(cache, group["evaluations"], question_ids)
        general = metrics["general"]
        rows.append({
            "id": group["id"],
            "label": group["label"],
            "evaluations": group["evaluations"],
            "metrics": metrics,
            "general": general,
            "average": general["average"],
            "favorable": favorable_percent(general),
            "participation": participation_metrics(
                group["evaluations"],
                response_count=metrics["response_count"],
                enrollments_by_classroom=enrollments,
            ),
            "evaluation_count": len(group["evaluations"]),
        })
    rows.sort(key=lambda row: normalize_text(row["label"]))
    return rows


def attach_variation(rows, previous_rows):
    previous = {row["id"]: row for row in previous_rows}
    for row in rows:
        before = previous.get(row["id"])
        delta = None
        if before and before["general"]["released"] and row["general"]["released"]:
            delta = round(row["general"]["average"] - before["general"]["average"], 2)
        row["previous_average"] = before["general"]["average"] if before and before["general"]["released"] else None
        row["delta"] = delta
        row["signal"] = change_signal(delta) if delta is not None else ""
    return rows


def comparison(current_metrics, previous_metrics, current_period, previous_period):
    if not previous_period:
        return {
            "valid": False,
            "reason": "Não há um ciclo encerrado equivalente anterior para comparar.",
        }
    if not current_metrics["general"]["released"] or not previous_metrics["general"]["released"]:
        return {
            "valid": False,
            "reason": "Um dos ciclos não reúne o mínimo de cinco respostas para comparação segura.",
        }
    current_average = current_metrics["general"]["average"]
    previous_average = previous_metrics["general"]["average"]
    delta = round(current_average - previous_average, 2)
    return {
        "valid": True,
        "current": {
            "period": current_period,
            "average": current_average,
            "count": current_metrics["general"]["count"],
        },
        "previous": {
            "period": previous_period,
            "average": previous_average,
            "count": previous_metrics["general"]["count"],
        },
        "delta": delta,
        "signal": change_signal(delta),
    }


def trend_chart(series, width=680, height=240, padding=38):
    """Coordenadas de um gráfico de linha acessível, com eixo de 1 a 5."""
    minimum, maximum = 1.0, 5.0
    span = maximum - minimum
    usable_width = width - padding * 2
    usable_height = height - padding * 2 - 14
    points = []
    for index, item in enumerate(series):
        x = padding + (usable_width * index / max(1, len(series) - 1))
        y = padding + usable_height * (1 - (item["value"] - minimum) / span)
        points.append({**item, "x": round(x, 1), "y": round(y, 1)})
    grid = []
    for value in range(1, 6):
        y = round(padding + usable_height * (1 - (value - minimum) / span), 1)
        grid.append({"value": value, "y": y, "label": str(value)})
    return {
        "points": points,
        "polyline": " ".join(f"{point['x']},{point['y']}" for point in points),
        "width": width,
        "height": height,
        "padding": padding,
        "grid": grid,
        "axis_x": round(padding + usable_height, 1),
        "first_x": padding,
        "last_x": round(width - padding, 1),
        "has_line": len(points) > 1,
    }


def distribution_bars(distribution):
    if not distribution:
        return []
    maximum = max(item["count"] for item in distribution) or 1
    total = sum(item["count"] for item in distribution) or 1
    return [
        {
            "score": item["score"],
            "count": item["count"],
            "height": round(item["count"] * 100 / maximum, 1),
            "percent": round(item["count"] * 100 / total, 1),
        }
        for item in distribution
    ]


def svg_bars(items, width=680, row_height=34, label_width=190, padding=16):
    """Barras horizontais em SVG, uma linha por item."""
    rows = []
    usable = width - label_width - padding * 3 - 54
    for index, item in enumerate(items):
        value = item.get("value")
        width_value = round(usable * min(max((value or 0) / 5, 0), 1), 1) if value is not None else 0
        rows.append({
            **item,
            "y": padding + index * row_height,
            "bar_width": width_value,
            "label_x": padding,
            "bar_x": label_width,
            "value_x": round(label_width + usable + 8, 1),
        })
    return {
        "rows": rows,
        "width": width,
        "height": padding * 2 + max(1, len(rows)) * row_height,
        "label_width": label_width,
        "track_width": usable,
    }


def svg_dumbbell(rows, width=680, row_height=38, label_width=190, padding=18):
    """Dumbbell ciclo atual × anterior, com escala fixa de 1 a 5."""
    usable = width - label_width - padding * 2 - 66
    items = []
    for index, row in enumerate(rows):
        if row.get("average") is None or row.get("previous_average") is None:
            continue
        y = padding + index * row_height + row_height / 2
        current_x = label_width + usable * (row["average"] - 1) / 4
        previous_x = label_width + usable * (row["previous_average"] - 1) / 4
        items.append({
            **row,
            "y": round(y, 1),
            "current_x": round(current_x, 1),
            "previous_x": round(previous_x, 1),
        })
    return {
        "rows": items,
        "width": width,
        "height": padding * 2 + max(1, len(items)) * row_height,
        "label_width": label_width,
        "usable": usable,
        "padding": padding,
        "grid": [
            {"value": value, "x": round(label_width + usable * (value - 1) / 4, 1)}
            for value in range(1, 6)
        ],
    }


def ring_geometry(rate):
    radius = 54
    circumference = 2 * math.pi * radius
    value = min(max(rate or 0, 0), 100)
    return {
        "radius": radius,
        "circumference": round(circumference, 2),
        "offset": round(circumference * (1 - value / 100), 2),
        "rate": rate,
        "released": rate is not None,
    }


def heat_level(value, mode):
    if value is None:
        return ""
    if mode == "favorable":
        thresholds = ((80, "heat-4"), (60, "heat-3"), (40, "heat-2"), (20, "heat-1"))
    else:
        thresholds = ((4.5, "heat-4"), (3.5, "heat-3"), (2.5, "heat-2"), (1.5, "heat-1"))
    for threshold, level in thresholds:
        if value >= threshold:
            return level
    return "heat-0"


def heat_matrix(groups, questions, cache, question_ids, mode):
    columns = [{"id": question.pk, "text": question.text, "short_text": question.text if len(question.text) <= 34 else f"{question.text[:31]}..."} for question in questions]
    rows = []
    for group in groups.values():
        metrics = metrics_from_cache(cache, group["evaluations"], question_ids)
        by_id = {question.get("id"): question for question in metrics["questions"] if question.get("released")}
        cells = []
        for question in questions:
            item = by_id.get(question.pk)
            if not item:
                cells.append({"released": False, "display": "—", "value": None, "level": "", "detail": "Amostra insuficiente"})
                continue
            value = favorable_percent(item) if mode == "favorable" else item["average"]
            display = f"{value:.0f}%" if mode == "favorable" else f"{value:.2f}".replace(".", ",")
            cells.append({
                "released": True,
                "display": display,
                "value": value,
                "level": heat_level(value, mode),
                "detail": f"{display} · {item['count']} respostas",
            })
        rows.append({
            "id": group["id"],
            "label": group["label"],
            "cells": cells,
            "released": metrics["general"]["released"],
        })
    rows.sort(key=lambda row: normalize_text(row["label"]))
    return {"columns": columns, "rows": rows, "mode": mode}


def apply_search_sort(rows, search="", sort="label", direction="asc"):
    query = normalize_text(search)
    if query:
        rows = [row for row in rows if query in normalize_text(row["label"])]
    reverse = direction == "desc"
    if sort == "average":
        rows = sorted(rows, key=lambda row: row["average"] if row["average"] is not None else -1, reverse=reverse)
    elif sort == "responses":
        rows = sorted(rows, key=lambda row: row["metrics"]["response_count"], reverse=reverse)
    elif sort == "favorable":
        rows = sorted(rows, key=lambda row: row["favorable"] if row["favorable"] is not None else -1, reverse=reverse)
    else:
        rows = sorted(rows, key=lambda row: normalize_text(row["label"]), reverse=reverse)
    return rows


def build_link_rows(evaluations, cache, question_ids, enrollments):
    rows = []
    for evaluation in evaluations:
        assignment = evaluation.teaching_assignment
        metrics = metrics_from_cache(cache, [evaluation], question_ids)
        rows.append({
            "id": evaluation.pk,
            "evaluation": evaluation,
            "label": f"{assignment.teacher.get_full_name() or assignment.teacher.email} · {assignment.classroom.name} · {assignment.subject.name}",
            "teacher": assignment.teacher.get_full_name() or assignment.teacher.email,
            "classroom": assignment.classroom.name,
            "subject": assignment.subject.name,
            "metrics": metrics,
            "general": metrics["general"],
            "average": metrics["general"]["average"],
            "favorable": favorable_percent(metrics["general"]),
            "participation": participation_metrics(
                [evaluation],
                response_count=metrics["response_count"],
                enrollments_by_classroom=enrollments,
            ),
            "evaluation_count": 1,
        })
    rows.sort(key=lambda row: normalize_text(row["label"]))
    return rows


def build_chips(period, filters, dimension, heat_mode, teacher_scope=False):
    from django.urls import reverse

    base = "accounts:teacher_results" if teacher_scope else "accounts:results"
    chips = [{"label": "Ciclo", "value": period.name, "remove_url": _chip_url(base, period, filters, drop="ciclo", teacher_scope=teacher_scope)}]
    labels = {"professor": "Professor", "disciplina": "Disciplina", "turma": "Turma"}
    for key in ("professor", "disciplina", "turma"):
        if filters.get(key):
            chips.append({
                "label": labels[key],
                "value": filters.get(f"{key}_label", filters[key]),
                "remove_url": _chip_url(base, period, filters, drop=key, teacher_scope=teacher_scope),
            })
    if not teacher_scope and dimension:
        chips.append({
            "label": "Dimensão",
            "value": dict(DIMENSIONS).get(dimension, dimension),
            "remove_url": _chip_url(base, period, filters, drop="dimensao", teacher_scope=teacher_scope),
        })
    return chips


def _chip_url(name, period, filters, *, drop, teacher_scope=False):
    from django.urls import reverse

    params = {"ciclo": period.pk}
    for key, value in filters.items():
        if key.endswith("_label") or key == drop or not value:
            continue
        params[key] = value
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"{reverse(name)}?{query}"


def base_url(name, period, filters, extra=None, *, teacher_scope=False):
    from django.urls import reverse

    params = {"ciclo": period.pk}
    for key, value in filters.items():
        if key.endswith("_label") or not value:
            continue
        params[key] = value
    for key, value in (extra or {}).items():
        if value:
            params[key] = value
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"{reverse(name)}?{query}"


def _metric_caches(evaluations_by_period, questions_by_period):
    all_evaluations = [evaluation for evaluations in evaluations_by_period.values() for evaluation in evaluations]
    cache = answers_cache(all_evaluations)
    enrollments = enrollments_for(all_evaluations)
    question_ids = {pk: [question.pk for question in questions] for pk, questions in questions_by_period.items()}
    metrics = {}

    def metrics_for(period):
        if period.pk not in metrics:
            metrics[period.pk] = metrics_from_cache(cache, evaluations_by_period.get(period.pk, []), question_ids[period.pk])
        return metrics[period.pk]

    return cache, enrollments, question_ids, metrics_for


def _filter_options(evaluations, filters, questions_by_period):
    """Opções dos filtros, derivadas das avaliações já carregadas."""
    teachers, classrooms, subjects = {}, {}, {}
    for evaluation in evaluations:
        assignment = evaluation.teaching_assignment
        if assignment.teacher.role == User.Role.TEACHER:
            teachers[assignment.teacher_id] = assignment.teacher
        classrooms[assignment.classroom_id] = assignment.classroom
        subjects[assignment.subject_id] = assignment.subject
    options = {
        "teachers": sorted(teachers.values(), key=lambda item: normalize_text(item.get_full_name() or item.email)),
        "classrooms": sorted(classrooms.values(), key=lambda item: normalize_text(item.name)),
        "subjects": sorted(subjects.values(), key=lambda item: normalize_text(item.name)),
    }
    # Rótulos dos chips, sem consultas extras.
    if filters.get("professor"):
        teacher = teachers.get(int(filters["professor"]))
        filters["professor_label"] = (teacher.get_full_name() or teacher.email) if teacher else filters["professor"]
    if filters.get("disciplina"):
        subject = subjects.get(int(filters["disciplina"]))
        filters["disciplina_label"] = subject.name if subject else filters["disciplina"]
    if filters.get("turma"):
        classroom = classrooms.get(int(filters["turma"]))
        filters["turma_label"] = classroom.name if classroom else filters["turma"]
    return options


def build_coordination_panel(request, school, today=None):
    today = today or timezone.localdate()
    periods = list(
        EvaluationPeriod.objects.filter(school=school, is_published=True).order_by("-starts_on", "-pk")
    )
    if not periods:
        return {
            "periods": [],
            "teacher_scope": False,
            "tabs": RESULTS_TABS,
            "tab": "visao-geral",
            "dimensions": DIMENSIONS,
            "heat_modes": HEAT_MODES,
            "sorts": SORTS,
            "minimum": MINIMUM_DISCLOSURE_COUNT,
        }

    questions_by_period = periods_questions(periods)
    period = select_period(periods, request.GET.get("ciclo", ""))
    filters = parse_filters(request)
    tab = request.GET.get("aba", "visao-geral")
    if tab not in dict(RESULTS_TABS):
        tab = "visao-geral"
    dimension = request.GET.get("dimensao", "teacher")
    if dimension not in dict(DIMENSIONS):
        dimension = "teacher"
    heat_mode = request.GET.get("matriz", "average")
    if heat_mode not in dict(HEAT_MODES):
        heat_mode = "average"

    comparables = comparable_periods(period, periods, questions_by_period)
    chart_periods = list(reversed(comparables)) + [period]
    considered = {item.pk: item for item in chart_periods}
    evaluations_by_period = {pk: [] for pk in considered}
    for evaluation in (
        TeacherEvaluation.objects.filter(period_id__in=considered)
        .select_related(
            "period",
            "teaching_assignment__teacher",
            "teaching_assignment__classroom",
            "teaching_assignment__subject",
        )
        .order_by(
            "teaching_assignment__classroom__name",
            "teaching_assignment__subject__name",
            "teaching_assignment__teacher__first_name",
        )
    ):
        evaluations_by_period[evaluation.period_id].append(evaluation)

    all_period_evaluations = evaluations_by_period[period.pk]
    options = _filter_options(all_period_evaluations, filters, questions_by_period)
    filtered_by_period = {
        pk: filter_evaluations(evaluations, filters) for pk, evaluations in evaluations_by_period.items()
    }
    cache, enrollments, question_ids, metrics_for = _metric_caches(filtered_by_period, questions_by_period)

    base_evaluations = filtered_by_period[period.pk]
    metrics = metrics_for(period)
    previous = comparables[0] if comparables else None
    previous_metrics = metrics_for(previous) if previous else None
    participation = participation_metrics(
        base_evaluations,
        response_count=metrics["response_count"],
        enrollments_by_classroom=enrollments,
    )

    series = []
    for chart_period in chart_periods:
        general = metrics_for(chart_period)["general"]
        if general["released"]:
            series.append({
                "period": chart_period,
                "value": general["average"],
                "count": general["count"],
            })

    questions = questions_by_period[period.pk]
    question_rows = build_question_rows(
        questions, metrics, previous_metrics if previous else None
    )

    dimension_groups = group_evaluations(base_evaluations, dimension)
    dimension_rows = build_dimension_rows(
        dimension_groups, cache, question_ids[period.pk], enrollments
    )
    previous_dimension_rows = (
        build_dimension_rows(
            group_evaluations(filtered_by_period[previous.pk], dimension),
            cache,
            question_ids[previous.pk],
            enrollments,
        )
        if previous
        else []
    )
    attach_variation(dimension_rows, previous_dimension_rows)

    link_rows = build_link_rows(base_evaluations, cache, question_ids[period.pk], enrollments)
    previous_links = {
        row["evaluation"].teaching_assignment_id: row
        for row in build_link_rows(filtered_by_period[previous.pk], cache, question_ids[previous.pk], enrollments)
    } if previous else {}
    for row in link_rows:
        before = previous_links.get(row["evaluation"].teaching_assignment_id)
        delta = None
        if before and before["general"]["released"] and row["general"]["released"]:
            delta = round(row["general"]["average"] - before["general"]["average"], 2)
        row["delta"] = delta
        row["signal"] = change_signal(delta) if delta is not None else ""

    matrix = heat_matrix(dimension_groups, questions, cache, question_ids[period.pk], heat_mode)

    compare_period = next(
        (item for item in comparables if str(item.pk) == request.GET.get("comparar", "")),
        previous,
    )
    compare_metrics = metrics_for(compare_period) if compare_period else None
    compare_result = comparison(metrics, compare_metrics, period, compare_period)
    compare_questions = (
        build_question_rows(questions, compare_metrics, metrics) if compare_metrics else []
    )
    compare_dimension_rows = (
        build_dimension_rows(
            group_evaluations(filtered_by_period[compare_period.pk], dimension),
            cache,
            question_ids[compare_period.pk],
            enrollments,
        )
        if compare_period
        else []
    )
    compare_dimensions = []
    for row in dimension_rows:
        before = next((item for item in compare_dimension_rows if item["id"] == row["id"]), None)
        delta = None
        if before and before["general"]["released"] and row["general"]["released"]:
            delta = round(row["general"]["average"] - before["general"]["average"], 2)
        compare_dimensions.append({
            **row,
            "compare_average": before["general"]["average"] if before and before["general"]["released"] else None,
            "delta": delta,
            "signal": change_signal(delta) if delta is not None else "",
        })
    compare_dimensions.sort(key=lambda row: normalize_text(row["label"]))

    pending_comments = AnonymousComment.objects.filter(
        evaluation__period=period,
        status=AnonymousComment.Status.PENDING,
    ).count()

    dimension_rows_for_export = apply_search_sort(
        dimension_rows,
        request.GET.get("busca", ""),
        request.GET.get("ordem", "label"),
        request.GET.get("direcao", "asc"),
    )
    link_rows_for_export = apply_search_sort(
        link_rows,
        request.GET.get("busca", ""),
        request.GET.get("ordem", "label"),
        request.GET.get("direcao", "asc"),
    )

    extra = {"dimensao": dimension, "matriz": heat_mode}
    return {
        "school": school,
        "periods": periods,
        "period": period,
        "status": period_status(period, today),
        "tab": tab,
        "teacher_scope": False,
        "tabs": RESULTS_TABS,
        "dimensions": DIMENSIONS,
        "dimension": dimension,
        "dimension_label": dict(DIMENSIONS)[dimension],
        "heat_modes": HEAT_MODES,
        "heat_mode": heat_mode,
        "heat_mode_label": dict(HEAT_MODES)[heat_mode],
        "sorts": SORTS,
        "filters": filters,
        "has_filters": any(filters.get(key) for key in ("professor", "disciplina", "turma")),
        "chips": build_chips(period, filters, dimension, heat_mode),
        "teachers": options["teachers"],
        "classrooms": options["classrooms"],
        "subjects": options["subjects"],
        "base_evaluations": base_evaluations,
        "metrics": metrics,
        "general_bars": distribution_bars(metrics["general"]["distribution"]),
        "participation": participation,
        "ring": ring_geometry(participation["rate"]),
        "previous_period": previous,
        "comparison": comparison(metrics, previous_metrics, period, previous),
        "trend": trend_chart(series),
        "series": series,
        "question_rows": question_rows,
        "question_bars": svg_bars([
            {"label": row["text"], "value": row["average"], "count": row["count"], "released": row["released"]}
            for row in question_rows
        ]),
        "dimension_rows": dimension_rows,
        "dimension_bars": svg_bars([
            {"label": row["label"], "value": row["average"], "count": row["metrics"]["response_count"], "released": row["general"]["released"]}
            for row in dimension_rows[:CHART_PAGE_SIZE]
        ]),
        "dimension_dumbbell": svg_dumbbell(dimension_rows[:CHART_PAGE_SIZE]),
        "matrix": matrix,
        "link_rows": link_rows,
        "link_bars": svg_bars([
            {"label": row["label"], "value": row["average"], "count": row["metrics"]["response_count"], "released": row["general"]["released"]}
            for row in link_rows[:CHART_PAGE_SIZE]
        ]),
        "compare_periods": comparables,
        "compare_period": compare_period,
        "compare_result": compare_result,
        "compare_questions": compare_questions,
        "compare_dimensions": compare_dimensions,
        "compare_series": series,
        "compare_trend": trend_chart(series),
        "pending_comments": pending_comments,
        "provisional": period.is_open,
        "coordinator_metrics": coordinator_metrics(school, today),
        "minimum": MINIMUM_DISCLOSURE_COUNT,
        "page_size": LIST_PAGE_SIZE,
        "dimension_rows_for_export": dimension_rows_for_export,
        "link_rows_for_export": link_rows_for_export,
        "results_url": base_url("accounts:results", period, filters, extra),
        "export_url": base_url("accounts:results_export", period, filters, {**extra, "tipo": "painel"}),
        "dimension_export_url": base_url("accounts:results_export", period, filters, {**extra, "tipo": "dimensoes"}),
        "link_export_url": base_url("accounts:results_export", period, filters, {**extra, "tipo": "vinculos"}),
    }


def build_teacher_panel(request, teacher, today=None):
    today = today or timezone.localdate()
    periods = list(
        EvaluationPeriod.objects.filter(
            school=teacher.school,
            is_published=True,
            teacher_evaluations__teaching_assignment__teacher=teacher,
        )
        .distinct()
        .order_by("-starts_on", "-pk")
    )
    if not periods:
        return {
            "periods": [],
            "tabs": (("visao-geral", "Visão geral"), ("perguntas", "Perguntas"), ("vinculos", "Vínculos"), ("comparar", "Comparação")),
            "tab": "visao-geral",
            "teacher_scope": True,
            "sorts": SORTS,
            "minimum": MINIMUM_DISCLOSURE_COUNT,
        }
    questions_by_period = periods_questions(periods)
    period = select_period(periods, request.GET.get("ciclo", ""))
    filters = parse_filters(request, teacher_scope=True)
    tab = request.GET.get("aba", "visao-geral")
    tabs = (("visao-geral", "Visão geral"), ("perguntas", "Perguntas"), ("vinculos", "Vínculos"), ("comparar", "Comparação"))
    if tab not in dict(tabs):
        tab = "visao-geral"
    comparables = comparable_periods(period, periods, questions_by_period)
    chart_periods = list(reversed(comparables)) + [period]
    considered = {item.pk: item for item in chart_periods}
    evaluations_by_period = {pk: [] for pk in considered}
    for evaluation in (
        TeacherEvaluation.objects.filter(period_id__in=considered, teaching_assignment__teacher=teacher)
        .select_related("period", "teaching_assignment__teacher", "teaching_assignment__classroom", "teaching_assignment__subject")
        .order_by("teaching_assignment__classroom__name", "teaching_assignment__subject__name")
    ):
        evaluations_by_period[evaluation.period_id].append(evaluation)
    options = _filter_options(evaluations_by_period[period.pk], filters, questions_by_period)
    filtered_by_period = {
        pk: filter_evaluations(evaluations, filters) for pk, evaluations in evaluations_by_period.items()
    }
    cache, enrollments, question_ids, metrics_for = _metric_caches(filtered_by_period, questions_by_period)
    base_evaluations = filtered_by_period[period.pk]
    metrics = metrics_for(period)
    previous = comparables[0] if comparables else None
    previous_metrics = metrics_for(previous) if previous else None
    participation = participation_metrics(
        base_evaluations,
        response_count=metrics["response_count"],
        enrollments_by_classroom=enrollments,
    )
    series = []
    for chart_period in chart_periods:
        general = metrics_for(chart_period)["general"]
        if general["released"]:
            series.append({"period": chart_period, "value": general["average"], "count": general["count"]})
    questions = questions_by_period[period.pk]
    question_rows = build_question_rows(questions, metrics, previous_metrics if previous else None)
    link_rows = build_link_rows(base_evaluations, cache, question_ids[period.pk], enrollments)
    previous_links = {
        row["evaluation"].teaching_assignment_id: row
        for row in build_link_rows(filtered_by_period[previous.pk], cache, question_ids[previous.pk], enrollments)
    } if previous else {}
    for row in link_rows:
        before = previous_links.get(row["evaluation"].teaching_assignment_id)
        delta = None
        if before and before["general"]["released"] and row["general"]["released"]:
            delta = round(row["general"]["average"] - before["general"]["average"], 2)
        row["delta"] = delta
        row["signal"] = change_signal(delta) if delta is not None else ""
    compare_period = next(
        (item for item in comparables if str(item.pk) == request.GET.get("comparar", "")),
        previous,
    )
    compare_metrics = metrics_for(compare_period) if compare_period else None
    return {
        "periods": periods,
        "period": period,
        "status": {
            "key": "open" if period.is_open else "closed",
            "label": "Em andamento" if period.is_open else "Encerrado",
        },
        "tab": tab,
        "teacher_scope": True,
        "tabs": tabs,
        "sorts": SORTS,
        "filters": filters,
        "has_filters": any(filters.get(key) for key in ("disciplina", "turma")),
        "chips": build_chips(period, filters, None, None, teacher_scope=True),
        "classrooms": options["classrooms"],
        "subjects": options["subjects"],
        "metrics": metrics,
        "general_bars": distribution_bars(metrics["general"]["distribution"]),
        "participation": participation,
        "ring": ring_geometry(participation["rate"]),
        "previous_period": previous,
        "comparison": comparison(metrics, previous_metrics, period, previous),
        "trend": trend_chart(series),
        "series": series,
        "question_rows": question_rows,
        "question_bars": svg_bars([
            {"label": row["text"], "value": row["average"], "count": row["count"], "released": row["released"]}
            for row in question_rows
        ]),
        "link_rows": link_rows,
        "link_bars": svg_bars([
            {"label": row["label"], "value": row["average"], "count": row["metrics"]["response_count"], "released": row["general"]["released"]}
            for row in link_rows[:CHART_PAGE_SIZE]
        ]),
        "compare_periods": comparables,
        "compare_period": compare_period,
        "compare_result": comparison(metrics, compare_metrics, period, compare_period),
        "compare_questions": build_question_rows(questions, compare_metrics, metrics) if compare_metrics else [],
        "compare_series": series,
        "compare_trend": trend_chart(series),
        "provisional": period.is_open,
        "coordinator_metrics": coordinator_metrics(teacher.school, today),
        "school_metrics": school_general_metrics(
            TeacherEvaluation.objects.filter(teaching_assignment__classroom__school=teacher.school)
        ),
        "minimum": MINIMUM_DISCLOSURE_COUNT,
        "page_size": LIST_PAGE_SIZE,
        "link_rows_for_export": apply_search_sort(
            link_rows,
            request.GET.get("busca", ""),
            request.GET.get("ordem", "label"),
            request.GET.get("direcao", "asc"),
        ),
        "results_url": base_url("accounts:teacher_results", period, filters, teacher_scope=True),
        "export_url": base_url("accounts:teacher_results_export", period, filters, teacher_scope=True),
        "link_export_url": base_url("accounts:teacher_results_export", period, filters, teacher_scope=True),
    }
