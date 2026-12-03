import csv
from io import BytesIO, StringIO


def evaluation_csv(evaluation, metrics):
    output = StringIO(newline="")
    writer = csv.writer(output)
    assignment = evaluation.teaching_assignment
    writer.writerow(["Relatório agregado TRILHA"])
    writer.writerow(["Professor", assignment.teacher.get_full_name()])
    writer.writerow(["Disciplina", assignment.subject.name])
    writer.writerow(["Turma", assignment.classroom.name])
    writer.writerow(["Período", evaluation.period.name])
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
        f"BT /F1 10 Tf 50 688 Td <{_pdf_text('Período: ' + evaluation.period.name + ' (' + evaluation.period.starts_on.strftime('%d/%m/%Y') + ' a ' + evaluation.period.ends_on.strftime('%d/%m/%Y') + ')')}> Tj ET",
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
