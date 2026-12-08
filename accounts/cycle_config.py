"""Regras compartilhadas do questionário e dos participantes de um ciclo."""
from collections import OrderedDict

from django.db import transaction
from django.db.models import Count

from .models import (
    EvaluationPeriodQuestion,
    EvaluationQuestion,
    EvaluationPeriod,
    TeacherEvaluation,
    TeachingAssignment,
)


MINIMUM_QUESTIONS = 3
WIZARD_STEPS = (
    ("dados", "Dados e período"),
    ("questionario", "Questionário"),
    ("vinculos", "Participantes"),
    ("revisao", "Revisão final"),
)
WIZARD_STEP_KEYS = tuple(key for key, _ in WIZARD_STEPS)


def period_status(period, today):
    """Situação exibida de um ciclo, considerando publicação e datas."""
    if not period.is_published:
        return {"key": "draft", "label": "Rascunho"}
    if period.starts_on > today:
        return {"key": "scheduled", "label": "Agendado"}
    if period.ends_on < today:
        return {"key": "closed", "label": "Encerrado"}
    return {"key": "open", "label": "Em andamento"}


def catalog_questions():
    """Lista curada e editável apenas pela administração da TRILHA."""
    return EvaluationQuestion.objects.order_by("position", "id")


def active_catalog_questions():
    return catalog_questions().filter(is_active=True)


def selection_queryset(period):
    return period.question_selection.select_related("question").order_by("position", "id")


def period_selections(period):
    """Seleção de perguntas do ciclo, carregada uma vez por requisição."""
    cached = getattr(period, "_selections_cache", None)
    if cached is None:
        cached = list(selection_queryset(period))
        period._selections_cache = cached
    return cached


def reset_period_cache(period):
    for attribute in ("_selections_cache", "_questions_cache", "_has_responses"):
        period.__dict__.pop(attribute, None)


def questions_for_period(period):
    """Perguntas efetivas do ciclo.

    Ciclos migrados sem seleção explícita usam o catálogo ativo como padrão,
    preservando o comportamento anterior à configuração por ciclo.
    """
    cached = getattr(period, "_questions_cache", None)
    if cached is None:
        selected = [selection.question for selection in period_selections(period)]
        cached = selected or list(active_catalog_questions())
        period._questions_cache = cached
    return list(cached)


def questions_for_period_ids(period):
    return [question.pk for question in questions_for_period(period)]


def default_selection(period):
    """Copia o catálogo ativo para o ciclo, mantendo a ordem curada."""
    existing = set(selection_queryset(period).values_list("question_id", flat=True))
    position = len(existing)
    for question in active_catalog_questions():
        if question.pk in existing:
            continue
        position += 1
        EvaluationPeriodQuestion.objects.create(period=period, question=question, position=position)


def questionnaire_validation(period):
    """Valida o questionário segundo as regras de participação do produto."""
    selections = list(period_selections(period))
    errors = []
    warnings = []
    if not selections:
        errors.append("Selecione ao menos uma pergunta do catálogo para este ciclo.")
    elif len(selections) < MINIMUM_QUESTIONS:
        errors.append(
            f"Selecione ao menos {MINIMUM_QUESTIONS} perguntas para compor um questionário válido."
        )
    if selections and not any(selection.question.is_general for selection in selections):
        errors.append("Inclua a pergunta geral que compõe o indicador da escola.")
    if any(not selection.question.is_active for selection in selections):
        warnings.append(
            "Algumas perguntas selecionadas não estão mais ativas no catálogo. "
            "Elas continuam valendo para este ciclo para preservar o histórico."
        )
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "count": len(selections),
        "selections": selections,
    }


def selection_has_responses(period):
    cached = getattr(period, "_has_responses", None)
    if cached is None:
        cached = period.teacher_evaluations.filter(answer_sheets__isnull=False).exists()
        period._has_responses = cached
    return cached


def questionnaire_is_locked(period):
    """Ciclos com respostas ou já iniciados preservam o questionário aplicado."""
    return selection_has_responses(period) or (period.is_published and period.has_started)


def save_selection(period, question_ids, order=None):
    """Substitui a seleção do ciclo apenas quando ainda não há respostas."""
    if questionnaire_is_locked(period):
        raise ValueError("O questionário deste ciclo já foi aplicado e não pode ser alterado.")
    selected = list(EvaluationQuestion.objects.filter(pk__in=question_ids))
    allowed = {question.pk: question for question in selected}
    order = order or {}
    with transaction.atomic():
        period.question_selection.all().delete()
        for position, question_id in enumerate(question_ids, start=1):
            question = allowed.get(int(question_id)) if str(question_id).isdigit() else allowed.get(question_id)
            if not question:
                continue
            EvaluationPeriodQuestion.objects.create(
                period=period,
                question=question,
                position=int(order.get(question_id, order.get(str(question_id), position))),
            )
    reset_period_cache(period)
    return questionnaire_validation(period)


def eligible_assignments(school):
    return (
        TeachingAssignment.objects.filter(
            classroom__school=school,
            classroom__is_active=True,
            subject__school=school,
            subject__is_active=True,
            teacher__school=school,
            teacher__is_active=True,
            teacher__status="active",
        )
        .select_related("teacher", "classroom", "subject")
        .order_by("classroom__name", "subject__name", "teacher__first_name")
    )


def period_evaluations(period):
    return (
        TeacherEvaluation.objects.filter(period=period)
        .select_related(
            "teaching_assignment__teacher",
            "teaching_assignment__classroom",
            "teaching_assignment__subject",
        )
        .order_by("teaching_assignment__classroom__name", "teaching_assignment__subject__name")
    )


def participants_are_locked(period):
    """Não alterar silenciosamente o conjunto de participantes de ciclos em andamento."""
    return selection_has_responses(period) or (period.is_published and period.has_started)


def add_assignments(period, assignment_ids):
    existing = set(period.teacher_evaluations.values_list("teaching_assignment_id", flat=True))
    assignments = eligible_assignments(period.school).filter(pk__in=assignment_ids)
    created = 0
    with transaction.atomic():
        for assignment in assignments:
            if assignment.pk in existing:
                continue
            TeacherEvaluation.objects.create(teaching_assignment=assignment, period=period)
            created += 1
    return created


def remove_evaluation(period, evaluation_id):
    evaluation = period.teacher_evaluations.filter(pk=evaluation_id).first()
    if not evaluation:
        return False
    if evaluation.answer_sheets.exists() or evaluation.participations.exists():
        raise ValueError("Este vínculo já recebeu participações e permanece no histórico do ciclo.")
    evaluation.delete()
    return True


def participants_summary(period, evaluations=None):
    """Resumo agrupado por turma, com professores e disciplinas de cada vínculo.

    Recebe avaliações já anotadas com ``sheet_count`` quando a tela anterior já
    as carregou, evitando repetir a mesma consulta.
    """
    if evaluations is None:
        evaluations = period_evaluations(period).annotate(sheet_count=Count("answer_sheets"))
    groups = OrderedDict()
    for evaluation in evaluations:
        assignment = evaluation.teaching_assignment
        group = groups.setdefault(
            assignment.classroom_id,
            {
                "classroom": assignment.classroom,
                "items": [],
                "response_count": 0,
                "evaluation_count": 0,
            },
        )
        group["items"].append(evaluation)
        group["evaluation_count"] += 1
        group["response_count"] += evaluation.sheet_count
    return list(groups.values())


def participant_groups(school, mode, assignments=None):
    """Opções dos modais de seleção por professor, disciplina ou turma."""
    if assignments is None:
        assignments = eligible_assignments(school)
    groups = OrderedDict()
    for assignment in assignments:
        if mode == "professor":
            key = assignment.teacher_id
            label = assignment.teacher.get_full_name() or assignment.teacher.email
            detail = f"{assignment.classroom.name} · {assignment.subject.name}"
        elif mode == "disciplina":
            key = assignment.subject_id
            label = assignment.subject.name
            detail = f"{assignment.classroom.name} · {assignment.teacher.get_full_name() or assignment.teacher.email}"
        elif mode == "turma":
            key = assignment.classroom_id
            label = assignment.classroom.name
            detail = f"{assignment.subject.name} · {assignment.teacher.get_full_name() or assignment.teacher.email}"
        else:
            raise ValueError("Modo de seleção desconhecido.")
        group = groups.setdefault(
            key,
            {"id": key, "label": label, "items": [], "assignment_ids": []},
        )
        group["items"].append(assignment)
        group["assignment_ids"].append(assignment.pk)
    for group in groups.values():
        group["detail"] = f"{len(group['items'])} vínculo(s) elegível(is)"
    return list(groups.values())


def group_assignments(school, mode, ids):
    if mode not in {"professor", "disciplina", "turma"}:
        return []
    assignments = eligible_assignments(school)
    filters = {"professor": "teacher_id", "disciplina": "subject_id", "turma": "classroom_id"}
    return list(assignments.filter(**{f"{filters[mode]}__in": ids}))


def next_step(step):
    try:
        index = WIZARD_STEP_KEYS.index(step)
    except ValueError:
        return WIZARD_STEP_KEYS[0]
    if index + 1 >= len(WIZARD_STEP_KEYS):
        return WIZARD_STEP_KEYS[-1]
    return WIZARD_STEP_KEYS[index + 1]


def step_state(period, step):
    """Situação de cada etapa para orientar o que já foi configurado.

    Retorna a lista na ordem do assistente, com chave, rótulo, resumo e
    situação de conclusão de cada etapa.
    """
    validation = questionnaire_validation(period)
    evaluations = period.teacher_evaluations.count()
    states = {
        "dados": {"complete": bool(period.name and period.starts_on and period.ends_on), "detail": "Datas e instruções definidas."},
        "questionario": {
            "complete": validation["valid"],
            "detail": f"{validation['count']} {'pergunta selecionada' if validation['count'] == 1 else 'perguntas selecionadas'}." if validation["count"] else "Nenhuma pergunta selecionada.",
        },
        "vinculos": {
            "complete": evaluations > 0,
            "detail": f"{evaluations} {'vínculo participante' if evaluations == 1 else 'vínculos participantes'}." if evaluations else "Nenhum participante definido.",
        },
        "revisao": {
            "complete": period.is_published,
            "detail": "Ciclo ativo para os alunos." if period.is_published else "Ciclo em rascunho: ainda não aparece para os alunos.",
        },
    }
    summary = []
    for key, label in WIZARD_STEPS:
        state = states[key]
        summary.append({
            "key": key,
            "label": label,
            "complete": state["complete"],
            "detail": state["detail"],
            "current": key == step,
        })
    return summary
