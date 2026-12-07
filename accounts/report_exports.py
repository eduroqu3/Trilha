import csv
from io import BytesIO, StringIO


def _number(value):
    if value is None:
        return "—"
    return f"{value:.2f}".replace(".", ",")


def _percent(value):
    if value is None:
        return "—"
    return f"{value:.1f}%".replace(".", ",")


def _filters_label(context):
    labels = {"professor": "Professor", "disciplina": "Disciplina", "turma": "Turma"}
    parts = []
    for key, label in labels.items():
        value = context["filters"].get(f"{key}_label")
        if value:
            parts.append(f"{label}: {value}")
    return "; ".join(parts) or "Sem filtros adicionais"


def _write_question_rows(writer, rows):
    writer.writerow(["Pergunta", "Média", "Favorável (4-5)", "Respostas válidas", "Média do ciclo comparado", "Variação"])
    for row in rows:
        if not row["released"]:
            writer.writerow([row["text"], "Oculto: mínimo de cinco respostas não atingido", "", "", "", ""])
            continue
        writer.writerow([
            row["text"],
            _number(row["average"]),
            _percent(row["favorable"]),
            row["count"],
            _number(row.get("previous_average")),
            _number(row.get("delta")) if row.get("delta") is not None else "—",
        ])


def _write_dimension_rows(writer, rows, label):
    writer.writerow([label, "Vínculos", "Respostas", "Média geral", "Favorável (4-5)", "Participação", "Variação", "Situação"])
    for row in rows:
        if not row["general"]["released"]:
            writer.writerow([row["label"], row["evaluation_count"], "Oculto", "Oculto", "Oculto", "Oculto", "Oculto", "Aguardando amostra"])
            continue
        writer.writerow([
            row["label"],
            row["evaluation_count"],
            row["metrics"]["response_count"],
            _number(row["average"]),
            _percent(row["favorable"]),
            _percent(row["participation"]["rate"]),
            _number(row["delta"]) if row.get("delta") is not None else "—",
            "Liberado",
        ])


def _write_link_rows(writer, rows):
    writer.writerow(["Professor", "Turma", "Disciplina", "Respostas", "Média geral", "Favorável (4-5)", "Participação", "Variação", "Situação"])
    for row in rows:
        if not row["general"]["released"]:
            writer.writerow([row["teacher"], row["classroom"], row["subject"], "Oculto", "Oculto", "Oculto", "Oculto", "Oculto", "Aguardando amostra"])
            continue
        writer.writerow([
            row["teacher"],
            row["classroom"],
            row["subject"],
            row["metrics"]["response_count"],
            _number(row["average"]),
            _percent(row["favorable"]),
            _percent(row["participation"]["rate"]),
            _number(row["delta"]) if row.get("delta") is not None else "—",
            "Liberado",
        ])


def _write_header(writer, context, scope):
    period = context["period"]
    writer.writerow(["Relatório agregado TRILHA"])
    writer.writerow(["Escola", context.get("school").name if context.get("school") else ""])
    writer.writerow(["Leitura", scope])
    writer.writerow(["Ciclo", period.name])
    writer.writerow(["Datas", period.starts_on.isoformat(), period.ends_on.isoformat()])
    writer.writerow(["Filtros", _filters_label(context)])
    writer.writerow(["Respostas consideradas", context["metrics"]["response_count"]])
    writer.writerow(["Média geral", _number(context["metrics"]["general"]["average"])])
    writer.writerow(["Participação", _percent(context["participation"]["rate"])])
    writer.writerow([])


def panel_csv(context, kind="painel"):
    output = StringIO(newline="")
    writer = csv.writer(output)
    scope = {"painel": "Painel completo", "dimensoes": "Dimensões", "vinculos": "Vínculos", "professor": "Meus resultados"}[kind]
    _write_header(writer, context, scope)
    if kind == "painel":
        writer.writerow(["VISÃO GERAL"])
        _write_question_rows(writer, context["question_rows"])
        writer.writerow([])
        writer.writerow([f"DIMENSÕES · {context['dimension_label']}"])
        _write_dimension_rows(writer, context["dimension_rows"], context["dimension_label"])
        writer.writerow([])
        writer.writerow(["VÍNCULOS"])
        _write_link_rows(writer, context["link_rows"])
        writer.writerow([])
        writer.writerow(["COMPARAÇÃO"])
        if context["comparison"]["valid"]:
            writer.writerow([
                "Ciclo comparado",
                context["comparison"]["previous"]["period"].name,
                _number(context["comparison"]["previous"]["average"]),
                "Variação",
                _number(context["comparison"]["delta"]),
                context["comparison"]["signal"],
            ])
        else:
            writer.writerow(["Comparação indisponível", context["comparison"]["reason"]])
    elif kind == "dimensoes":
        _write_dimension_rows(writer, context["dimension_rows_for_export"], context["dimension_label"])
    elif kind == "vinculos":
        _write_link_rows(writer, context["link_rows_for_export"])
    else:
        writer.writerow(["PERGUNTAS"])
        _write_question_rows(writer, context["question_rows"])
        writer.writerow([])
        writer.writerow(["VÍNCULOS"])
        _write_link_rows(writer, context["link_rows_for_export"])
        writer.writerow([])
        writer.writerow(["COMPARAÇÃO"])
        if context["comparison"]["valid"]:
            writer.writerow([
                "Ciclo comparado",
                context["comparison"]["previous"]["period"].name,
                _number(context["comparison"]["previous"]["average"]),
                "Variação",
                _number(context["comparison"]["delta"]),
                context["comparison"]["signal"],
            ])
        else:
            writer.writerow(["Comparação indisponível", context["comparison"]["reason"]])
    writer.writerow([])
    writer.writerow(["Apenas dados agregados. Nenhuma identidade ou resposta individual foi exportada. Recortes abaixo de cinco respostas permanecem ocultos."])
    return "\ufeff" + output.getvalue()


def evaluation_csv(evaluation, metrics):
    output = StringIO(newline="")
    writer = csv.writer(output)
    assignment = evaluation.teaching_assignment
    writer.writerow(["Relatório agregado TRILHA"])
    writer.writerow(["Professor", assignment.teacher.get_full_name()])
    writer.writerow(["Disciplina", assignment.subject.name])
    writer.writerow(["Turma", assignment.classroom.name])
    writer.writerow(["Ciclo", evaluation.period.name])
    writer.writerow(["Datas", evaluation.period.starts_on.isoformat(), evaluation.period.ends_on.isoformat()])
    writer.writerow(["Respostas consideradas", metrics["response_count"]])
    writer.writerow([])
    writer.writerow(["Pergunta", "Média", "Respostas válidas", "Nota 1", "Nota 2", "Nota 3", "Nota 4", "Nota 5"])
    for question in metrics["questions"]:
        if not question.get("released"):
            writer.writerow([question["text"], "Oculto: mínimo de cinco respostas não atingido", "", "", "", "", "", ""])
            continue
        distribution = {item["score"]: item["count"] for item in question["distribution"]}
        writer.writerow([
            question["text"],
            f'{question["average"]:.2f}',
            question["count"],
            *[distribution.get(score, 0) for score in range(1, 6)],
        ])
    return "\ufeff" + output.getvalue()


def _pdf_text(value):
    return str(value).encode("cp1252", errors="replace").hex().upper()


def evaluation_pdf(evaluation, metrics):
    assignment = evaluation.teaching_assignment
    commands = [
        "0.13 0.42 0.34 rg 0 790 595 52 re f",
        f"BT /F1 20 Tf 50 807 Td <{_pdf_text('TRILHA | Relatório agregado')}> Tj ET",
        f"BT /F1 10 Tf 50 760 Td <{_pdf_text('Resultados pedagógicos — consulta protegida por limiar de anonimato')}> Tj ET",
        f"BT /F1 11 Tf 50 728 Td <{_pdf_text('Professor: ' + assignment.teacher.get_full_name())}> Tj ET",
        f"BT /F1 11 Tf 50 708 Td <{_pdf_text('Disciplina: ' + assignment.subject.name + ' | Turma: ' + assignment.classroom.name)}> Tj ET",
        f"BT /F1 10 Tf 50 688 Td <{_pdf_text('Ciclo: ' + evaluation.period.name + ' (' + evaluation.period.starts_on.strftime('%d/%m/%Y') + ' a ' + evaluation.period.ends_on.strftime('%d/%m/%Y') + ')')}> Tj ET",
        f"BT /F1 10 Tf 50 668 Td <{_pdf_text(str(metrics['response_count']) + ' respostas consideradas neste recorte')}> Tj ET",
        "0.84 0.82 0.76 RG 50 650 m 545 650 l S",
    ]
    y = 625
    for question in metrics["questions"]:
        title = question["text"]
        if len(title) > 92:
            title = title[:89] + "..."
        commands.append(f"BT /F1 10 Tf 50 {y} Td <{_pdf_text(title)}> Tj ET")
        y -= 17
        if not question.get("released"):
            commands.append(f"BT /F1 9 Tf 50 {y} Td <{_pdf_text('Resultado oculto: minimo de cinco respostas nao atingido')}> Tj ET")
            y -= 28
            continue
        summary = f"Media {question['average']:.2f} | {question['count']} respostas validas"
        commands.append(f"BT /F1 15 Tf 50 {y} Td <{_pdf_text(summary)}> Tj ET")
        y -= 17
        distribution = {item["score"]: item["count"] for item in question["distribution"]}
        max_count = max(distribution.values(), default=1)
        for score in range(1, 6):
            count = distribution.get(score, 0)
            bar_width = round(180 * count / max_count) if count else 0
            commands.append(f"BT /F1 8 Tf 50 {y + 2} Td <{_pdf_text(str(score))}> Tj ET")
            commands.append(f"0.13 0.42 0.34 rg 72 {y} {bar_width} 9 re f")
            commands.append(f"BT /F1 8 Tf {80 + bar_width} {y + 2} Td <{_pdf_text(str(count))}> Tj ET")
            y -= 12
        y -= 12
    commands.extend([
        "0.84 0.82 0.76 RG 50 44 m 545 44 l S",
        f"BT /F1 8 Tf 50 27 Td <{_pdf_text('Apenas dados agregados. Nenhuma identidade ou resposta individual foi exportada.')}> Tj ET",
    ])
    stream = "\n".join(commands).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = BytesIO()
    output.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(f"{number} 0 obj\n".encode("ascii"))
        output.write(body)
        output.write(b"\nendobj\n")
    xref_offset = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return output.getvalue()
