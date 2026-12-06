from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AnonymousAnswer, AnonymousAnswerSheet, AnonymousComment, AuditLog, Classroom, CoordinatorEvaluationControl, CoordinatorRating, Enrollment, EvaluationParticipation, EvaluationPeriod, EvaluationQuestion, Invitation, School, Subject, TeacherEvaluation, TeachingAssignment, User


@admin.register(User)
class TrilhaUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "role", "status", "school", "email_verified", "must_change_password")
    list_filter = ("role", "status", "email_verified", "must_change_password")
    search_fields = ("email", "first_name", "last_name")
    fieldsets = ((None, {"fields": ("email", "password")}), ("Perfil", {"fields": ("first_name", "last_name", "school", "role", "status", "email_verified", "must_change_password")}), ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role", "school")})),


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name", "approval_status", "is_active", "created_by", "approved_by", "created_at")
    list_filter = ("approval_status", "is_active")
    search_fields = ("name", "slug", "created_by__email")
    readonly_fields = ("created_at", "approved_at")
    exclude = (
        "reminders_enabled",
        "reminder_days_before",
        "reminder_offsets",
        "reminder_send_time",
        "reminder_timezone",
        "last_reminder_run_at",
    )
admin.site.register(Invitation)
admin.site.register(AuditLog)
admin.site.register(Classroom)
admin.site.register(Subject)
admin.site.register(Enrollment)
admin.site.register(TeachingAssignment)
admin.site.register(EvaluationPeriod)
admin.site.register(EvaluationQuestion)
admin.site.register(TeacherEvaluation)
admin.site.register(EvaluationParticipation)
admin.site.register(AnonymousAnswerSheet)
admin.site.register(AnonymousAnswer)
admin.site.register(AnonymousComment)
admin.site.register(CoordinatorEvaluationControl)
admin.site.register(CoordinatorRating)
