from django.db import migrations, models


class Migration(migrations.Migration):
    """Índices do painel de resultados, reconstruídos a partir do banco aplicado."""

    dependencies = [
        ("accounts", "0011_enable_row_level_security"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="evaluationperiod",
            index=models.Index(
                fields=["school", "is_published", "starts_on"],
                name="period_school_pub_start_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="teacherevaluation",
            index=models.Index(
                fields=["period", "teaching_assignment"],
                name="eval_period_assignment_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="anonymouscomment",
            index=models.Index(
                fields=["status", "evaluation"],
                name="comment_status_eval_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="anonymousanswer",
            index=models.Index(
                fields=["question", "score"],
                name="answer_question_score_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="coordinatorrating",
            index=models.Index(
                fields=["school", "month"],
                name="rating_school_month_idx",
            ),
        ),
    ]
