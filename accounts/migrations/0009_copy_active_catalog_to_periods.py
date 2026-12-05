from django.db import migrations


def copy_catalog(apps, schema_editor):
    EvaluationPeriod = apps.get_model("accounts", "EvaluationPeriod")
    EvaluationQuestion = apps.get_model("accounts", "EvaluationQuestion")
    EvaluationPeriodQuestion = apps.get_model("accounts", "EvaluationPeriodQuestion")
    questions = list(EvaluationQuestion.objects.filter(is_active=True).order_by("position", "id"))
    if not questions:
        return
    for period in EvaluationPeriod.objects.all().iterator():
        if EvaluationPeriodQuestion.objects.filter(period_id=period.pk).exists():
            continue
        EvaluationPeriodQuestion.objects.bulk_create([
            EvaluationPeriodQuestion(period_id=period.pk, question_id=question.pk, position=position)
            for position, question in enumerate(questions, start=1)
        ])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0008_emaildelivery_error_message_and_more"),
    ]

    operations = [
        migrations.RunPython(copy_catalog, noop),
    ]
