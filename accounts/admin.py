from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AuditLog, Invitation, School, User


@admin.register(User)
class TrilhaUserAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "first_name", "role", "status", "school", "email_verified")
    list_filter = ("role", "status", "email_verified")
    search_fields = ("email", "first_name", "last_name")
    fieldsets = ((None, {"fields": ("email", "password")}), ("Perfil", {"fields": ("first_name", "last_name", "school", "role", "status", "email_verified")}), ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role", "school")})),


admin.site.register(School)
admin.site.register(Invitation)
admin.site.register(AuditLog)
